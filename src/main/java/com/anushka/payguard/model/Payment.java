package com.anushka.payguard.model;

import jakarta.persistence.*;
import java.time.Instant;

/**
 * One payment. The database UNIQUE(merchant, idempotency_key) constraint is
 * what prevents double charges: two identical requests at the same time,
 * only one INSERT wins. Redis/code checks cannot guarantee this.
 * Money is integer paise. Never floats for money.
 */
@Entity
@Table(name = "payments",
       uniqueConstraints = @UniqueConstraint(name = "uq_merchant_idempotency_key",
                                             columnNames = {"merchant", "idempotency_key"}))
public class Payment {
    @Id private String id;
    @Column(nullable = false) private String merchant;
    @Column(name = "idempotency_key", nullable = false) private String idempotencyKey;
    @Column(nullable = false) private long amount; // paise
    @Column(nullable = false) private String currency;
    @Enumerated(EnumType.STRING) @Column(nullable = false) private PaymentStatus status;
    @Column(nullable = false) private Instant createdAt;
    @Column(nullable = false) private Instant updatedAt;

    protected Payment() {}
    public Payment(String id, String merchant, String idempotencyKey, long amount, String currency) {
        this.id = id; this.merchant = merchant; this.idempotencyKey = idempotencyKey;
        this.amount = amount; this.currency = currency;
        this.status = PaymentStatus.PENDING;
        this.createdAt = this.updatedAt = Instant.now();
    }
    public String getId() { return id; }
    public String getMerchant() { return merchant; }
    public String getIdempotencyKey() { return idempotencyKey; }
    public long getAmount() { return amount; }
    public String getCurrency() { return currency; }
    public PaymentStatus getStatus() { return status; }
    public void setStatus(PaymentStatus s) { this.status = s; this.updatedAt = Instant.now(); }
    public Instant getCreatedAt() { return createdAt; }
    public Instant getUpdatedAt() { return updatedAt; }
}
