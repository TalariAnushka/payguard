// In-browser simulator used ONLY when the Spring Boot backend is offline.
// It follows the same rules (idempotency key, UNKNOWN, recovery) so the
// checkout app still demonstrates the idea. The UI labels this mode clearly.

let seq = 0;
const state = {
  payments: [
    { id: 'pay_demo8f31ac', merchant: 'demo-shop', amount: 50000, currency: 'INR', status: 'SUCCESS', idempotencyKey: 'demo-seed-1', createdAt: new Date(Date.now() - 42e5).toISOString() },
    { id: 'pay_demo51bd90', merchant: 'bookstore', amount: 129900, currency: 'INR', status: 'SUCCESS', idempotencyKey: 'demo-seed-2', createdAt: new Date(Date.now() - 36e5).toISOString() },
    { id: 'pay_demo77e2c4', merchant: 'demo-shop', amount: 25000, currency: 'INR', status: 'FAILED', idempotencyKey: 'demo-seed-3', createdAt: new Date(Date.now() - 18e5).toISOString() },
  ],
  bankCharged: new Set(['pay_demo8f31ac', 'pay_demo51bd90']),
};

const wait = (ms) => new Promise((r) => setTimeout(r, ms));

function stats() {
  const success = state.payments.filter((p) => p.status === 'SUCCESS');
  const total = success.reduce((s, p) => s + p.amount, 0);
  return {
    payments: state.payments.length,
    success: success.length,
    unknown: state.payments.filter((p) => p.status === 'UNKNOWN').length,
    bankCharges: state.bankCharged.size,
    doubleCharges: 0,
    ledgerDebit: total,
    ledgerCredit: total,
    ledgerBalanced: true,
    outboxPending: 0,
  };
}

export const demo = {
  async stats() { return stats(); },
  async payments() { return [...state.payments]; },
  async pay(merchant, amount, key, bankMode) {
    await wait(450);
    const existing = state.payments.find(
      (p) => p.merchant === merchant && p.idempotencyKey === key);
    if (existing) {
      if (existing.amount !== amount)
        throw new Error('same Idempotency-Key, different amount/currency');
      return { ...existing, duplicate: true };
    }
    const p = {
      id: 'pay_demo' + (++seq).toString(16).padStart(6, '0'),
      merchant, amount, currency: 'INR',
      status: bankMode === 'crash_after_charge' ? 'UNKNOWN' : 'SUCCESS',
      idempotencyKey: key, createdAt: new Date().toISOString(),
    };
    state.payments.unshift(p);
    state.bankCharged.add(p.id);
    return { ...p, duplicate: false };
  },
  async killServer() {
    await wait(600);
    const p = {
      id: 'pay_demo' + (++seq).toString(16).padStart(6, '0'),
      merchant: 'demo-shop', amount: 50000, currency: 'INR', status: 'UNKNOWN',
      idempotencyKey: 'demo-kill-' + seq, createdAt: new Date().toISOString(),
    };
    state.payments.unshift(p);
    state.bankCharged.add(p.id); // bank took the money, then we crashed
    return { crashed_payment: { ...p, duplicate: false }, recovered: [], stats: stats() };
  },
  async recovery() {
    await wait(500);
    const recovered = [];
    for (const p of state.payments) {
      if (p.status === 'UNKNOWN' || p.status === 'PENDING') {
        p.status = state.bankCharged.has(p.id) ? 'SUCCESS' : 'FAILED';
        recovered.push({ payment_id: p.id, result: p.status });
      }
    }
    return recovered;
  },
  async reconcile() {
    await wait(400);
    const checked = state.payments.filter((p) => p.status === 'SUCCESS').length;
    return { checked, bank_rows: state.bankCharged.size, flags: [], clean: true };
  },
  async publishOutbox() { return { published: 0, events: [] }; },
};
