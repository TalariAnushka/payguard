package com.anushka.payguard.web;

import com.anushka.payguard.model.BankCharge;
import com.anushka.payguard.service.FakeBankService;
import com.anushka.payguard.service.PaymentService;
import org.springframework.http.*;
import org.springframework.web.bind.annotation.*;

import java.util.*;

/** REST API. Amounts are integer paise (50000 = ₹500). */
@RestController
class PaymentController {
    private final PaymentService service;
    PaymentController(PaymentService service) { this.service = service; }

    public record CreatePayment(String merchant, long amount, String currency, String bankMode) {}

    @PostMapping("/payments")
    PaymentService.PaymentResult create(
            @RequestHeader("Idempotency-Key") String idempotencyKey,
            @RequestBody CreatePayment body) {
        return service.createPayment(body.merchant(), idempotencyKey, body.amount(),
                                     body.currency(), body.bankMode());
    }

    /** App history: all payments, newest first. */
    @GetMapping("/payments")
    List<Map<String, Object>> list() {
        return service.listPayments().stream().map(p -> Map.<String, Object>of(
            "id", p.getId(), "merchant", p.getMerchant(), "amount", p.getAmount(),
            "currency", p.getCurrency(), "status", p.getStatus().name(),
            "idempotencyKey", p.getIdempotencyKey(),
            "createdAt", p.getCreatedAt().toString())).toList();
    }

    @GetMapping("/payments/{id}")
    ResponseEntity<?> get(@PathVariable String id) {
        return service.getPayment(id)
            .<ResponseEntity<?>>map(p -> ResponseEntity.ok(Map.of(
                "id", p.getId(), "merchant", p.getMerchant(), "amount", p.getAmount(),
                "currency", p.getCurrency(), "status", p.getStatus().name())))
            .orElseGet(() -> ResponseEntity.status(404).body(Map.of("error", "not found")));
    }
}

@RestController
class BankController {
    private final FakeBankService bank;
    BankController(FakeBankService bank) { this.bank = bank; }

    public record Charge(String paymentId, long amount, String mode) {}

    @PostMapping("/charge")
    FakeBankService.ChargeResult charge(@RequestBody Charge body) {
        return bank.charge(body.paymentId(), body.amount(),
                           body.mode() == null ? "success" : body.mode());
    }

    @GetMapping("/charge/{paymentId}")
    ResponseEntity<?> get(@PathVariable String paymentId) {
        return bank.getCharge(paymentId)
            .<ResponseEntity<?>>map(c -> ResponseEntity.ok(Map.of(
                "paymentId", c.getPaymentId(), "amount", c.getAmount(), "status", c.getStatus())))
            .orElseGet(() -> ResponseEntity.status(404).body(Map.of("error", "no charge")));
    }
}

@RestController
class AdminController {
    private final PaymentService service;
    AdminController(PaymentService service) { this.service = service; }

    @PostMapping("/recovery/run")
    List<Map<String, String>> recovery() { return service.runRecovery(); }

    @PostMapping("/outbox/publish")
    Map<String, Object> publish() {
        List<String> events = service.publishOutbox();
        return Map.of("published", events.size(), "events", events);
    }

    public record ReconcileRequest(String csv) {}

    @PostMapping("/reconciliation")
    Map<String, Object> reconcile(@RequestBody ReconcileRequest body) {
        return service.reconcile(body.csv());
    }

    @GetMapping(value = "/bank-statement.csv", produces = "text/csv")
    String statement() { return service.bankStatementCsv(); }

    @GetMapping("/api/stats")
    PaymentService.Stats stats() { return service.stats(); }

    /** Demo: crash after the bank charges. Payment goes UNKNOWN,
     *  then recovery fixes it - with no second charge. */
    @PostMapping("/api/demo/kill")
    Map<String, Object> kill() {
        String key = "demo-kill-" + UUID.randomUUID();
        var crashed = service.createPayment("demo-shop", key, 50000, "INR", "crash_after_charge");
        var recovered = service.runRecovery();
        return Map.of("crashed_payment", crashed, "recovered", recovered,
                      "stats", service.stats());
    }
}

/** React checkout app (frontend/, built into static/app/). */
@org.springframework.stereotype.Controller
class AppController {
    @GetMapping({"/app", "/app/", "/dashboard", "/dashboard/"})
    String app() { return "forward:/app/index.html"; }
}

@RestControllerAdvice
class ErrorHandler {
    @ExceptionHandler(RuntimeException.class)
    ResponseEntity<Map<String, String>> handle(RuntimeException e) {
        String name = e.getClass().getSimpleName();
        int code = name.equals("ConflictException") ? 409
                 : name.equals("BankTimeoutException") ? 504
                 : e instanceof IllegalArgumentException ? 400 : 500;
        if (code == 500) e.printStackTrace();
        return ResponseEntity.status(code).body(Map.of("error", String.valueOf(e.getMessage())));
    }
}
