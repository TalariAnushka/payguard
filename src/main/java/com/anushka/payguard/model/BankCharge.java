package com.anushka.payguard.model;

import jakarta.persistence.*;
import java.time.Instant;

/** The fake bank's record. payment_id is the primary key, so the bank
 *  remembers every ID forever: a retry with the same ID can never
 *  create a second charge. */
@Entity
@Table(name = "bank_charges")
public class BankCharge {
    @Id @Column(name = "payment_id") private String paymentId;
    @Column(nullable = false) private long amount;
    @Column(nullable = false) private String status; // SUCCESS or FAILED
    @Column(nullable = false) private Instant createdAt;

    protected BankCharge() {}
    public BankCharge(String paymentId, long amount, String status) {
        this.paymentId = paymentId; this.amount = amount; this.status = status;
        this.createdAt = Instant.now();
    }
    public String getPaymentId() { return paymentId; }
    public long getAmount() { return amount; }
    public String getStatus() { return status; }
}
