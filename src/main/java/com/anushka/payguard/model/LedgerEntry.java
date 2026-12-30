package com.anushka.payguard.model;

import jakarta.persistence.*;

/** Double-entry ledger: every success writes one debit + one matching
 *  credit, so totals always balance. UNIQUE(payment_id, account) makes
 *  writing the ledger idempotent too. */
@Entity
@Table(name = "ledger",
       uniqueConstraints = @UniqueConstraint(columnNames = {"payment_id", "account"}))
public class LedgerEntry {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY) private Long id;
    @Column(name = "payment_id", nullable = false) private String paymentId;
    @Column(nullable = false) private String account;
    @Column(nullable = false) private long debit;
    @Column(nullable = false) private long credit;

    protected LedgerEntry() {}
    public LedgerEntry(String paymentId, String account, long debit, long credit) {
        this.paymentId = paymentId; this.account = account;
        this.debit = debit; this.credit = credit;
    }
}
