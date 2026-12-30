package com.anushka.payguard;

import com.anushka.payguard.service.FakeBankService;
import com.anushka.payguard.service.PaymentService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;

import java.util.*;
import java.util.concurrent.*;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Each test uses a unique merchant so tests never interfere.
 * Chaos size: mvn test -Dchaos.n=20000  (default 2000)
 */
@SpringBootTest
class PayGuardTest {
    @Autowired PaymentService service;
    @Autowired FakeBankService bank;

    private String merchant() { return "shop-" + UUID.randomUUID(); }

    @Test void duplicateReturnsSavedResultNoSecondCharge() {
        String m = merchant();
        var first = service.createPayment(m, "k1", 50000, "INR", "success");
        var again = service.createPayment(m, "k1", 50000, "INR", "success");
        assertEquals(first.id(), again.id());
        assertTrue(again.duplicate());
        assertEquals("SUCCESS", again.status());
    }

    @Test void sameKeyDifferentAmountIsConflict() {
        String m = merchant();
        service.createPayment(m, "k1", 50000, "INR", "success");
        RuntimeException e = assertThrows(RuntimeException.class,
            () -> service.createPayment(m, "k1", 60000, "INR", "success"));
        assertEquals("ConflictException", e.getClass().getSimpleName());
    }

    @Test void crashAfterChargeGoesUnknownThenRecoversOnce() {
        String m = merchant();
        var crashed = service.createPayment(m, "k1", 50000, "INR", "crash_after_charge");
        assertEquals("UNKNOWN", crashed.status()); // never FAILED
        service.runRecovery();
        var after = service.getPayment(crashed.id()).orElseThrow();
        assertEquals("SUCCESS", after.getStatus().name());
        // Retry after recovery: saved result, still one charge.
        var retry = service.createPayment(m, "k1", 50000, "INR", "success");
        assertTrue(retry.duplicate());
        assertEquals(0, service.stats().doubleCharges());
        assertTrue(service.stats().ledgerBalanced());
    }

    @Test void timeoutNoChargeRecoversToFailed() {
        String m = merchant();
        var p = service.createPayment(m, "k1", 50000, "INR", "timeout_no_charge");
        assertEquals("UNKNOWN", p.status());
        service.runRecovery();
        assertEquals("FAILED", service.getPayment(p.id()).orElseThrow().getStatus().name());
    }

    @Test void bankItselfIsIdempotent() {
        String pid = "pay_bank_" + UUID.randomUUID();
        var a = bank.charge(pid, 1000, "success");
        var b = bank.charge(pid, 1000, "success");
        assertFalse(a.duplicate()); assertTrue(b.duplicate());
    }

    @Test void reconciliationFlagsMissingAndMismatch() {
        String m = merchant();
        var p = service.createPayment(m, "k1", 50000, "INR", "success");
        String good = "payment_id,amount,status\n" + p.id() + ",50000,SUCCESS\n";
        // Other tests' payments also exist, so only check our flags appear correctly.
        var bad = service.reconcile("payment_id,amount,status\n" + p.id() + ",999,SUCCESS\npay_ghost,100,SUCCESS\n");
        @SuppressWarnings("unchecked")
        List<Map<String, Object>> flags = (List<Map<String, Object>>) bad.get("flags");
        assertTrue(flags.stream().anyMatch(f -> f.get("payment_id").equals(p.id())
                && f.get("issue").equals("amount_mismatch")));
        assertTrue(flags.stream().anyMatch(f -> f.get("issue").equals("missing_in_payguard")));
        assertNotNull(good);
    }

    @Test void outboxPublishesOnce() {
        String m = merchant();
        service.createPayment(m, "k1", 50000, "INR", "success");
        service.publishOutbox();
        assertEquals(0, service.stats().outboxPending());
        assertTrue(service.publishOutbox().isEmpty());
    }

    @Test void hundredConcurrentIdenticalRequestsOneCharge() throws Exception {
        String m = merchant();
        long chargesBefore = bank.successCount();
        int n = 100;
        ExecutorService pool = Executors.newFixedThreadPool(20);
        CountDownLatch start = new CountDownLatch(1);
        List<Future<PaymentService.PaymentResult>> futures = new ArrayList<>();
        for (int i = 0; i < n; i++) {
            futures.add(pool.submit(() -> {
                start.await();
                return service.createPayment(m, "same-key", 50000, "INR", "success");
            }));
        }
        start.countDown();
        Set<String> ids = new HashSet<>();
        for (var f : futures) ids.add(f.get(60, TimeUnit.SECONDS).id());
        pool.shutdown();
        assertEquals(1, ids.size(), "all 100 requests must return the same payment");
        assertEquals(chargesBefore + 1, bank.successCount(), "exactly one bank charge");
    }

    @Test void chaosDuplicatesAndCrashesZeroDoubleCharges() {
        int n = Integer.getInteger("chaos.n", 2000);
        String m = merchant();
        Random random = new Random(42);
        List<String> keys = new ArrayList<>();
        long start = System.currentTimeMillis();
        for (int i = 0; i < n; i++) {
            String key;
            if (!keys.isEmpty() && random.nextDouble() < 0.20) {
                key = keys.get(random.nextInt(keys.size())); // duplicate tap
            } else {
                key = "chaos-" + i;
                keys.add(key);
            }
            String mode = random.nextDouble() < 0.05 ? "crash_after_charge" : "success";
            service.createPayment(m, key, 50000, "INR", mode);
        }
        service.runRecovery();
        service.publishOutbox();
        var stats = service.stats();
        System.out.printf("CHAOS requests=%d unique_keys=%d double_charges=%d "
                + "ledger_balanced=%s outbox_pending=%d elapsed_ms=%d%n",
            n, keys.size(), stats.doubleCharges(), stats.ledgerBalanced(),
            stats.outboxPending(), System.currentTimeMillis() - start);
        assertEquals(0, stats.doubleCharges());
        assertTrue(stats.ledgerBalanced());
        assertEquals(0, stats.unknown());
    }
}
