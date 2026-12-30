package com.anushka.payguard.repo;
import com.anushka.payguard.model.*;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
import java.util.Optional;
public interface PaymentRepository extends JpaRepository<Payment, String> {
    Optional<Payment> findByMerchantAndIdempotencyKey(String merchant, String idempotencyKey);
    List<Payment> findByStatusIn(List<PaymentStatus> statuses);
    long countByStatus(PaymentStatus status);
    List<Payment> findByStatus(PaymentStatus status);
}
