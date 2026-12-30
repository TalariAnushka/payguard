import { useEffect, useState } from 'react';
import { api } from './api.js';
import { demo } from './demo.js';

const inr = (paise) => '₹' + (paise / 100).toLocaleString('en-IN');
const newKey = () => 'order-' + Math.random().toString(36).slice(2, 10);
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

const ITEMS = [
  { name: 'Wireless earbuds', note: 'Demo Shop · Order #1042', amount: 50000 },
  { name: 'Notebook set', note: 'Demo Shop · Order #1043', amount: 19900 },
  { name: 'Backpack', note: 'Demo Shop · Order #1044', amount: 129900 },
];

export default function App() {
  const [live, setLive] = useState(null);
  const [tab, setTab] = useState('checkout');
  const [screen, setScreen] = useState('checkout');
  const [item, setItem] = useState(ITEMS[0]);
  const [method, setMethod] = useState('UPI');
  const [key, setKey] = useState(newKey);
  const [payment, setPayment] = useState(null);
  const [duplicateBlocked, setDuplicateBlocked] = useState(false);
  const [recovered, setRecovered] = useState(false);
  const [frozen, setFrozen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [history, setHistory] = useState([]);
  const [stats, setStats] = useState(null);

  const client = live ? api : demo;

  async function refresh(c = client) {
    try {
      const [s, p] = await Promise.all([c.stats(), c.payments()]);
      setStats(s); setHistory(p);
    } catch { /* keep last */ }
  }

  useEffect(() => {
    api.stats()
      .then(async (s) => { setLive(true); setStats(s); setHistory(await api.payments()); })
      .catch(async () => { setLive(false); setStats(await demo.stats()); setHistory(await demo.payments()); });
  }, []);

  function finish(result, dup = false) {
    setPayment(result); setDuplicateBlocked(dup || !!result.duplicate);
    setScreen('receipt'); refresh();
  }

  async function pay() {
    setError(''); setBusy(true); setFrozen(false); setDuplicateBlocked(false);
    setScreen('processing');
    const freezeTimer = setTimeout(() => setFrozen(true), 1100);
    try {
      const [result] = await Promise.all([
        client.pay('demo-shop', item.amount, key),
        wait(2100),
      ]);
      finish(result);
    } catch (e) { setError(e.message); setScreen('checkout'); }
    clearTimeout(freezeTimer); setBusy(false);
  }

  async function tapAgain() {
    try {
      const result = await client.pay('demo-shop', item.amount, key);
      finish(result, true);
    } catch (e) { setError(e.message); }
  }

  async function killServer() {
    setError(''); setBusy(true); setScreen('processing'); setFrozen(false);
    try {
      await wait(700);
      const result = await client.pay('demo-shop', item.amount, key, 'crash_after_charge');
      setPayment(result); setScreen('unknown'); refresh();
    } catch (e) { setError(e.message); setScreen('checkout'); }
    setBusy(false);
  }

  async function recover() {
    setBusy(true);
    try {
      await wait(600);
      await client.recovery();
      const list = await client.payments();
      const fixed = list.find((p) => p.id === payment.id) || { ...payment, status: 'SUCCESS' };
      setRecovered(true); finish(fixed);
    } catch (e) { setError(e.message); }
    setBusy(false);
  }

  function newOrder() {
    setKey(newKey()); setPayment(null); setRecovered(false);
    setDuplicateBlocked(false); setScreen('checkout'); setTab('checkout');
  }

  return (
    <div className="stage">
      <div className="phone">
        <div className="notch" />
        <header>
          <div className="brand"><span className="shield">🛡️</span> PayGuard</div>
          <span className={'pill ' + (live ? 'live' : 'demo')}>
            {live === null ? 'Connecting…' : live ? '● Live · Spring Boot' : 'Demo data — backend offline'}
          </span>
        </header>

        {tab === 'history' ? (
          <main>
            <h1>History</h1>
            <p className="sub">Every payment, charged at most once.</p>
            {history.length === 0 && <p className="empty">No payments yet.</p>}
            {history.map((p) => (
              <div className="row" key={p.id}>
                <div>
                  <div className="row-title">{p.merchant}</div>
                  <div className="row-note mono">{p.id} · {p.idempotencyKey}</div>
                </div>
                <div className="row-right">
                  <div className="row-amt">{inr(p.amount)}</div>
                  <span className={'badge ' + p.status.toLowerCase()}>{p.status}</span>
                </div>
              </div>
            ))}
            {stats && (
              <div className="strip">
                Double charges <b>{stats.doubleCharges}</b> · Ledger{' '}
                {stats.ledgerBalanced ? 'balanced ✓' : 'mismatch'} · Bank charges {stats.bankCharges}
              </div>
            )}
          </main>
        ) : screen === 'checkout' ? (
          <main>
            <h1>Checkout</h1>
            <p className="sub">Pay once. Never twice.</p>
            <div className="card">
              {ITEMS.map((it) => (
                <button key={it.name} className={'item' + (item.name === it.name ? ' sel' : '')}
                        onClick={() => { setItem(it); setKey(newKey()); }}>
                  <span><b>{it.name}</b><small>{it.note}</small></span>
                  <span className="amt">{inr(it.amount)}</span>
                </button>
              ))}
              <div className="total"><span>Total</span><b>{inr(item.amount)}</b></div>
            </div>
            <div className="label">Pay with</div>
            <div className="methods">
              {['UPI', 'Card'].map((m) => (
                <button key={m} className={'method' + (method === m ? ' sel' : '')}
                        onClick={() => setMethod(m)}>
                  {m === 'UPI' ? '⚡ UPI' : '💳 Card'}
                  <small>{m === 'UPI' ? 'ann@okbank' : '•• 4242'}</small>
                </button>
              ))}
            </div>
            <div className="key mono">Idempotency-Key: {key}</div>
            {error && <div className="error">{error}</div>}
            <button className="pay" onClick={pay} disabled={busy || live === null}>
              Pay {inr(item.amount)}
            </button>
            <button className="kill" onClick={killServer} disabled={busy || live === null}>
              💥 Simulate: kill server mid-payment
            </button>
            <p className="fine">Protected by PayGuard — retries and crashes can’t charge you twice.</p>
          </main>
        ) : screen === 'processing' ? (
          <main className="center">
            <div className="spinner" />
            <h1>Processing…</h1>
            <p className="sub">{inr(item.amount)} via {method}</p>
            {frozen && (
              <div className="freeze">
                <p>😬 Still processing — app froze?</p>
                <button className="pay" onClick={tapAgain}>Tap Pay again</button>
                <small>Same Idempotency-Key, so it can’t charge twice.</small>
              </div>
            )}
          </main>
        ) : screen === 'unknown' ? (
          <main className="center">
            <div className="big-icon amber">?</div>
            <h1>Server crashed</h1>
            <span className="badge unknown">UNKNOWN</span>
            <p className="sub pad">
              The bank may have taken {inr(payment.amount)}. We don’t mark it
              FAILED — that would let you pay again and get charged twice.
            </p>
            <div className="card left">
              <div className="kv"><span>Payment</span><b className="mono">{payment.id}</b></div>
              <div className="kv"><span>Amount</span><b>{inr(payment.amount)} × 1</b></div>
            </div>
            <button className="pay" onClick={recover} disabled={busy}>
              {busy ? 'Asking the bank…' : 'Run recovery'}
            </button>
            <small className="fine">Recovery asks the bank with the same payment ID.</small>
          </main>
        ) : (
          <main className="center">
            <div className="big-icon green">✓</div>
            <h1>Payment successful</h1>
            {duplicateBlocked && <div className="stamp">DUPLICATE BLOCKED</div>}
            {recovered && <div className="stamp soft">RECOVERED AFTER CRASH</div>}
            <div className="receipt">
              <div className="kv"><span>Charged</span><b>{inr(payment.amount)} × 1</b></div>
              <div className="kv"><span>Double charges</span><b>0</b></div>
              <div className="kv"><span>Method</span><b>{method}</b></div>
              <div className="kv"><span>Payment ID</span><b className="mono">{payment.id}</b></div>
              <div className="kv"><span>Key</span><b className="mono">{key}</b></div>
              <div className="kv"><span>Status</span><span className="badge success">SUCCESS</span></div>
            </div>
            <button className="pay" onClick={newOrder}>New order</button>
            <button className="ghost" onClick={() => setTab('history')}>View history</button>
          </main>
        )}

        <nav>
          <button className={tab === 'checkout' ? 'sel' : ''} onClick={() => setTab('checkout')}>🛒<small>Checkout</small></button>
          <button className={tab === 'history' ? 'sel' : ''} onClick={() => { setTab('history'); refresh(); }}>🧾<small>History</small></button>
        </nav>
      </div>
      <p className="caption">PayGuard checkout app · Java Spring Boot + React</p>
    </div>
  );
}
