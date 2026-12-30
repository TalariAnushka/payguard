package com.anushka.payguard.model;

/** UNKNOWN means "bank may have taken the money, we don't know yet".
 *  It is never FAILED on a timeout, because FAILED would let the user
 *  pay again and get charged twice. */
public enum PaymentStatus { PENDING, SUCCESS, FAILED, UNKNOWN }
