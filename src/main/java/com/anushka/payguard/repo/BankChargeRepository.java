package com.anushka.payguard.repo;
import com.anushka.payguard.model.BankCharge;
import org.springframework.data.jpa.repository.*;
import java.util.List;
public interface BankChargeRepository extends JpaRepository<BankCharge, String> {
    long countByStatus(String status);
    List<BankCharge> findByStatus(String status);
    @Query("select count(distinct b.paymentId) from BankCharge b where b.status='SUCCESS'")
    long countDistinctSuccessfulPaymentIds();
}
