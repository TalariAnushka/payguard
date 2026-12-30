package com.anushka.payguard;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.scheduling.annotation.EnableScheduling;

/** PayGuard: a payment system that never charges twice. */
@SpringBootApplication
@EnableScheduling
public class PayGuardApplication {
    public static void main(String[] args) {
        SpringApplication.run(PayGuardApplication.class, args);
    }
}
