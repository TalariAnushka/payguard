// Talks to the Spring Boot backend. If the backend is off, callers
// fall back to the in-browser demo simulator (demo.js), clearly labelled.

async function req(path, options = {}) {
  const r = await fetch(path, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  const body = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(body.error || `HTTP ${r.status}`);
  return body;
}

export const api = {
  stats: () => req('/api/stats'),
  payments: () => req('/payments'),
  pay: (merchant, amountPaise, key, bankMode) =>
    req('/payments', {
      method: 'POST',
      headers: { 'Idempotency-Key': key },
      body: JSON.stringify({ merchant, amount: amountPaise, currency: 'INR', bankMode }),
    }),
  killServer: () => req('/api/demo/kill', { method: 'POST' }),
  recovery: () => req('/recovery/run', { method: 'POST' }),
  reconcile: async () => {
    const csv = await (await fetch('/bank-statement.csv')).text();
    return req('/reconciliation', { method: 'POST', body: JSON.stringify({ csv }) });
  },
  publishOutbox: () => req('/outbox/publish', { method: 'POST' }),
};
