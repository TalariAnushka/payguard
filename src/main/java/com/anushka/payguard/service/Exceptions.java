package com.anushka.payguard.service;
/** Same idempotency key reused with a different amount/currency -> HTTP 409. */
class ConflictException extends RuntimeException {
    ConflictException(String m) { super(m); }
}
/** Bank did not answer. The money may or may not be taken -> UNKNOWN. */
class BankTimeoutException extends RuntimeException {
    BankTimeoutException(String m) { super(m); }
}
