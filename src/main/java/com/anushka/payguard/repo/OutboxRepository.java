package com.anushka.payguard.repo;
import com.anushka.payguard.model.OutboxEvent;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
public interface OutboxRepository extends JpaRepository<OutboxEvent, Long> {
    boolean existsByPaymentIdAndEventType(String paymentId, String eventType);
    List<OutboxEvent> findByPublishedFalse();
    long countByPublishedFalse();
}
