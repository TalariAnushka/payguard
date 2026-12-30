package com.anushka.payguard.repo;
import com.anushka.payguard.model.LedgerEntry;
import org.springframework.data.jpa.repository.*;
public interface LedgerRepository extends JpaRepository<LedgerEntry, Long> {
    boolean existsByPaymentIdAndAccount(String paymentId, String account);
    @Query("select coalesce(sum(l.debit),0) from LedgerEntry l") long totalDebit();
    @Query("select coalesce(sum(l.credit),0) from LedgerEntry l") long totalCredit();
}
