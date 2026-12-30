package com.anushka.payguard.model;

import jakarta.persistence.*;

/** Transactional outbox: the payment.succeeded event is saved in the SAME
 *  transaction as the payment, then a publisher sends it to Kafka.
 *  A crash between DB save and Kafka publish cannot lose the event. */
@Entity
@Table(name = "outbox",
       uniqueConstraints = @UniqueConstraint(columnNames = {"payment_id", "event_type"}))
public class OutboxEvent {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY) private Long id;
    @Column(name = "payment_id", nullable = false) private String paymentId;
    @Column(name = "event_type", nullable = false) private String eventType;
    @Column(nullable = false, length = 1000) private String payload;
    @Column(nullable = false) private boolean published;

    protected OutboxEvent() {}
    public OutboxEvent(String paymentId, String eventType, String payload) {
        this.paymentId = paymentId; this.eventType = eventType; this.payload = payload;
    }
    public Long getId() { return id; }
    public String getPayload() { return payload; }
    public boolean isPublished() { return published; }
    public void setPublished(boolean p) { this.published = p; }
}
