package com.anushka.payguard.service;

import com.anushka.payguard.model.BankCharge;
import com.anushka.payguard.repo.BankChargeRepository;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;

import java.util.Optional;

/**
 * The fake bank. In production this is Razorpay/Stripe/a real bank API.
 * It remembers payment IDs forever: charge() with an ID it has seen
 * returns the first result and never charges again.
 * Modes simulate real failures: fail, timeout before charging, and the
 * scary one - crash AFTER charging (money taken, answer never arrives).
 */
@Service
public class FakeBankService {
    public record ChargeResult(String paymentId, long amount, String status, boolean duplicate) {}

    private final BankChargeRepository repo;
    private final TransactionTemplate tx;

    public FakeBankService(BankChargeRepository repo, PlatformTransactionManager tm) {
        this.repo = repo;
        this.tx = new TransactionTemplate(tm);
    }

    public ChargeResult charge(String paymentId, long amount, String mode) {
        Optional<BankCharge> existing = repo.findById(paymentId);
        if (existing.isPresent()) return toResult(existing.get(), amount, true);
        if ("timeout_no_charge".equals(mode)) {
            throw new BankTimeoutException("bank timed out, no charge taken");
        }
        String status = "fail".equals(mode) ? "FAILED" : "SUCCESS";
        try {
            // Own transaction: the charge is COMMITTED before we simulate
            // the crash, exactly like a real bank taking the money.
            tx.executeWithoutResult(s -> repo.saveAndFlush(new BankCharge(paymentId, amount, status)));
        } catch (DataIntegrityViolationException race) {
            return toResult(repo.findById(paymentId).orElseThrow(), amount, true);
        }
        if ("crash_after_charge".equals(mode) || "timeout_after_charge".equals(mode)) {
            throw new BankTimeoutException("bank charged, then connection died");
        }
        return new ChargeResult(paymentId, amount, status, false);
    }

    private ChargeResult toResult(BankCharge c, long amount, boolean duplicate) {
        if (c.getAmount() != amount) throw new ConflictException("bank: same paymentId, different amount");
        return new ChargeResult(c.getPaymentId(), c.getAmount(), c.getStatus(), duplicate);
    }

    public Optional<BankCharge> getCharge(String paymentId) { return repo.findById(paymentId); }
    public long successCount() { return repo.countByStatus("SUCCESS"); }
}
