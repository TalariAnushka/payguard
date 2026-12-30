package com.anushka.payguard.service;

import com.anushka.payguard.model.*;
import com.anushka.payguard.repo.*;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;

import java.util.*;
import java.util.stream.Collectors;

/**
 * Core payment flow:
 * 1. INSERT payment as PENDING (unique merchant+key). Duplicate request
 *    loses the insert race and gets the saved result - no new charge.
 * 2. Call the bank with our FIXED payment ID (bank dedupes on it too).
 * 3. SUCCESS -> ledger + outbox in one transaction.
 *    Timeout -> UNKNOWN, never FAILED.
 * 4. Recovery job asks the bank about stuck PENDING/UNKNOWN payments.
 */
@Service
public class PaymentService {
    public record PaymentResult(String id, String merchant, long amount, String currency,
                                String status, boolean duplicate) {}
    public record Stats(long payments, long success, long unknown, long bankCharges,
                        long doubleCharges, long ledgerDebit, long ledgerCredit,
                        boolean ledgerBalanced, long outboxPending) {}

    private final PaymentRepository payments;
    private final LedgerRepository ledger;
    private final OutboxRepository outbox;
    private final BankChargeRepository bankCharges;
    private final FakeBankService bank;
    private final TransactionTemplate tx;

    public PaymentService(PaymentRepository payments, LedgerRepository ledger,
                          OutboxRepository outbox, BankChargeRepository bankCharges,
                          FakeBankService bank, PlatformTransactionManager tm) {
        this.payments = payments; this.ledger = ledger; this.outbox = outbox;
        this.bankCharges = bankCharges; this.bank = bank;
        this.tx = new TransactionTemplate(tm);
    }

    public PaymentResult createPayment(String merchant, String idempotencyKey, long amount,
                                       String currency, String bankMode) {
        if (merchant == null || merchant.isBlank() || idempotencyKey == null || idempotencyKey.isBlank())
            throw new IllegalArgumentException("merchant and Idempotency-Key required");
        if (amount <= 0) throw new IllegalArgumentException("amount must be positive integer paise");
        String cur = (currency == null || currency.isBlank()) ? "INR" : currency;
        String mode = (bankMode == null || bankMode.isBlank()) ? "success" : bankMode;

        String pid = "pay_" + UUID.randomUUID().toString().replace("-", "").substring(0, 20);
        try {
            // Step 1: save PENDING first, in its own committed transaction,
            // BEFORE calling the bank. This row is our crash-proof memory.
            tx.executeWithoutResult(s ->
                payments.saveAndFlush(new Payment(pid, merchant, idempotencyKey, amount, cur)));
        } catch (DataIntegrityViolationException duplicate) {
            // Unique constraint saved us: this key was already used.
            Payment existing = awaitExisting(merchant, idempotencyKey);
            if (existing.getAmount() != amount || !existing.getCurrency().equals(cur))
                throw new ConflictException("same Idempotency-Key, different amount/currency");
            return result(existing, true);
        }

        // Step 2: call bank OUTSIDE any transaction, fixed payment ID.
        FakeBankService.ChargeResult charge;
        try {
            charge = bank.charge(pid, amount, mode);
        } catch (BankTimeoutException timeout) {
            setStatus(pid, PaymentStatus.UNKNOWN); // never FAILED
            return result(payments.findById(pid).orElseThrow(), false);
        }
        if ("SUCCESS".equals(charge.status())) finalizeSuccess(pid);
        else setStatus(pid, PaymentStatus.FAILED);
        return result(payments.findById(pid).orElseThrow(), false);
    }

    private Payment awaitExisting(String merchant, String key) {
        for (int i = 0; i < 50; i++) {
            Optional<Payment> p = payments.findByMerchantAndIdempotencyKey(merchant, key);
            if (p.isPresent()) return p.get();
            try { Thread.sleep(10); } catch (InterruptedException e) { Thread.currentThread().interrupt(); break; }
        }
        throw new IllegalStateException("duplicate key but payment not found");
    }

    private void setStatus(String pid, PaymentStatus status) {
        tx.executeWithoutResult(s -> payments.findById(pid).ifPresent(p -> p.setStatus(status)));
    }

    /** Status + ledger debit/credit + outbox event, one transaction.
     *  Idempotent: calling twice writes everything only once. */
    public void finalizeSuccess(String pid) {
        tx.executeWithoutResult(s -> {
            Payment p = payments.findById(pid).orElseThrow();
            if (p.getStatus() == PaymentStatus.SUCCESS) return;
            p.setStatus(PaymentStatus.SUCCESS);
            if (!ledger.existsByPaymentIdAndAccount(pid, "customer_clearing"))
                ledger.save(new LedgerEntry(pid, "customer_clearing", p.getAmount(), 0));
            String merchantAccount = "merchant_payable:" + p.getMerchant();
            if (!ledger.existsByPaymentIdAndAccount(pid, merchantAccount))
                ledger.save(new LedgerEntry(pid, merchantAccount, 0, p.getAmount()));
            if (!outbox.existsByPaymentIdAndEventType(pid, "payment.succeeded"))
                outbox.save(new OutboxEvent(pid, "payment.succeeded",
                    "{\"payment_id\":\"" + pid + "\",\"merchant\":\"" + p.getMerchant()
                    + "\",\"amount\":" + p.getAmount() + "}"));
        });
    }

    public Optional<Payment> getPayment(String pid) { return payments.findById(pid); }

    /** Dashboard list, newest first. */
    public List<Payment> listPayments() {
        return payments.findAll().stream()
            .sorted(Comparator.comparing(Payment::getCreatedAt).reversed())
            .collect(Collectors.toList());
    }

    /** Recovery job: stuck PENDING/UNKNOWN -> ask bank with same payment ID. */
    @Scheduled(fixedDelay = 30_000)
    public List<Map<String, String>> runRecovery() {
        List<Payment> stuck = payments.findByStatusIn(
            List.of(PaymentStatus.PENDING, PaymentStatus.UNKNOWN));
        List<Map<String, String>> recovered = new ArrayList<>();
        for (Payment p : stuck) {
            Optional<BankCharge> charge = bank.getCharge(p.getId());
            if (charge.isPresent() && "SUCCESS".equals(charge.get().getStatus())) {
                finalizeSuccess(p.getId());
                recovered.add(Map.of("payment_id", p.getId(), "result", "SUCCESS"));
            } else {
                setStatus(p.getId(), PaymentStatus.FAILED);
                recovered.add(Map.of("payment_id", p.getId(),
                    "result", charge.isPresent() ? "FAILED" : "FAILED_NO_BANK_CHARGE"));
            }
        }
        return recovered;
    }

    /** Outbox publisher: in production sends to Kafka topic payment.succeeded,
     *  here marks events published (same retry-safe pattern). */
    public List<String> publishOutbox() {
        return tx.execute(s -> {
            List<OutboxEvent> pending = outbox.findByPublishedFalse();
            pending.forEach(e -> e.setPublished(true));
            return pending.stream().map(OutboxEvent::getPayload).collect(Collectors.toList());
        });
    }

    /** Reconciliation: our SUCCESS payments vs bank statement CSV
     *  (payment_id,amount,status). Flags missing money / wrong amounts. */
    public Map<String, Object> reconcile(String csv) {
        Map<String, Long> bankRows = new HashMap<>();
        for (String line : csv.strip().split("\\R")) {
            String[] parts = line.split(",");
            if (parts.length < 2 || parts[0].trim().equals("payment_id")) continue;
            bankRows.put(parts[0].trim(), Long.parseLong(parts[1].trim()));
        }
        Map<String, Long> ours = payments.findByStatus(PaymentStatus.SUCCESS).stream()
            .collect(Collectors.toMap(Payment::getId, Payment::getAmount));
        List<Map<String, Object>> flags = new ArrayList<>();
        ours.forEach((pid, amount) -> {
            if (!bankRows.containsKey(pid))
                flags.add(Map.of("payment_id", pid, "issue", "missing_in_bank_statement"));
            else if (!bankRows.get(pid).equals(amount))
                flags.add(Map.of("payment_id", pid, "issue", "amount_mismatch",
                                 "ours", amount, "bank", bankRows.get(pid)));
        });
        bankRows.keySet().stream().filter(pid -> !ours.containsKey(pid))
            .forEach(pid -> flags.add(Map.of("payment_id", pid, "issue", "missing_in_payguard")));
        return Map.of("checked", ours.size(), "bank_rows", bankRows.size(),
                      "flags", flags, "clean", flags.isEmpty());
    }

    public String bankStatementCsv() {
        StringBuilder sb = new StringBuilder("payment_id,amount,status\n");
        bankCharges.findByStatus("SUCCESS").forEach(c ->
            sb.append(c.getPaymentId()).append(',').append(c.getAmount()).append(",SUCCESS\n"));
        return sb.toString();
    }

    public Stats stats() {
        long bankSuccess = bank.successCount();
        long distinct = bankCharges.countDistinctSuccessfulPaymentIds();
        long debit = ledger.totalDebit(), credit = ledger.totalCredit();
        return new Stats(payments.count(), payments.countByStatus(PaymentStatus.SUCCESS),
            payments.countByStatus(PaymentStatus.UNKNOWN), bankSuccess,
            bankSuccess - distinct, // extra charges for same payment id
            debit, credit, debit == credit, outbox.countByPublishedFalse());
    }

    private PaymentResult result(Payment p, boolean duplicate) {
        return new PaymentResult(p.getId(), p.getMerchant(), p.getAmount(),
                                 p.getCurrency(), p.getStatus().name(), duplicate);
    }
}
