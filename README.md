# PayGuard 🛡️ — never charge twice (Java / Spring Boot)


![PayGuard demo](demo/payguard-demo-v2.gif)

You pay ₹500, the app freezes, you tap Pay again. Without protection, you are
charged twice. Same when a server crashes after the bank takes money but
before the database saves it. **PayGuard sits between the shop's app and the
bank and makes double charges impossible.**

> "I built a small version of the reliability layer inside systems like
> Stripe and Juspay Hyperswitch, in Java Spring Boot. I ran chaos tests with
> random duplicates and random crashes after charging — **0 double charges**."

## Measured results (verified 2026-12-30, JDK 21, H2)
```
mvn test
Tests run: 9, Failures: 0, Errors: 0
CHAOS requests=2000 unique_keys=1609 double_charges=0 ledger_balanced=true

mvn test -Dtest='PayGuardTest#chaosDuplicatesAndCrashesZeroDoubleCharges' -Dchaos.n=20000
CHAOS requests=20000 unique_keys=16049 double_charges=0 ledger_balanced=true outbox_pending=0
```
100 concurrent identical requests = 1 payment, exactly 1 bank charge (test included).
Live jar check: duplicate returned same payment ID, different amount = HTTP 409,
kill-server demo UNKNOWN -> recovery -> SUCCESS, doubleCharges=0.

## Stack
Java 21 · Spring Boot 3.3 · Spring Data JPA · H2 (local) / PostgreSQL
(profile) · Redis + Kafka in `docker-compose.yml` (production-shaped;
outbox publisher marks events sent locally) · **React + Vite checkout app**
(`frontend/`)

## How it works
1. App sends payment with a unique **Idempotency-Key**.
2. PayGuard saves it as `PENDING` — DB has `UNIQUE(merchant, idempotency_key)`.
3. It calls the bank with its own **fixed payment ID**. The bank remembers IDs,
   so a retry with the same ID never charges again.
4. Saves `SUCCESS` / `FAILED`. On timeout saves **`UNKNOWN`, never `FAILED`** —
   the bank may have taken the money.
5. A repeated request returns the **saved result**, not a new charge.
   Same key + different amount → `409` error.
6. **Recovery job** (every 30s + `POST /recovery/run`) finds stuck
   `PENDING`/`UNKNOWN`, asks the bank what happened.
7. **Ledger:** every success = one debit + one matching credit. Totals balance.
8. **Outbox:** `payment.succeeded` event saved in the same transaction as the
   payment, then published — a crash cannot lose the event.
9. **Reconciliation:** compare our records with the bank's CSV statement,
   flag missing payments and wrong amounts.

Redis is only for speed (cache, rate limiting). **Postgres prevents
duplicates**, because Redis can lose data. Money is integer paise, never floats.

## Run
```bash
mvn spring-boot:run        # http://localhost:8000  (demo: Pay / Tap again / Kill server)
                           # React checkout app: http://localhost:8000/app/
mvn test                   # tests incl. 100 concurrent identical = 1 charge
mvn test -Dchaos.n=20000   # bigger chaos test (20% duplicates, 5% crash-after-charge)
docker compose up --build  # app + Postgres + Redis + Kafka
```
Needs JDK 21 + Maven 3.9. Local run uses H2 in-memory, nothing to install.
Postgres: `--spring.profiles.active=postgres` (see `application-postgres.properties`).

## React checkout app

`frontend/` is a Vite + React mobile checkout app: shop checkout with
UPI/card, Pay, app-freeze tap-again (duplicate blocked), kill-server
simulation, UNKNOWN recovery, success receipt charged once, and payment
history. It talks to the Spring Boot APIs; if the backend is off it
switches to clearly labelled demo data in the browser.

```bash
cd frontend && npm install
npm run dev     # http://localhost:5173/app/ (API proxied to :8000)
npm run build   # builds into src/main/resources/static/app/,
                # so Spring Boot serves it at /app/
```

![PayGuard checkout app](frontend/preview/app.png)
## API
- `POST /payments` header `Idempotency-Key: <key>` body `{"merchant":"shop","amount":50000}` (paise)
- `GET /payments` (list, newest first) · `GET /payments/{id}` · `POST /charge` (fake bank) · `GET /charge/{paymentId}`
- `POST /recovery/run` · `POST /outbox/publish` · `POST /reconciliation` `{"csv":"..."}`
- `GET /api/stats` · `POST /api/demo/kill` (crash-after-charge simulation)
- `GET /bank-statement.csv`

## Limits
Fake bank, single-node demo, H2 locally, Kafka publisher simulated by the
outbox table. Real system needs Postgres, real Kafka producer, bank
webhooks, refunds, multi-currency, and auth. The correctness ideas —
idempotency, UNKNOWN state, recovery, ledger, outbox, reconciliation — are
the real ones used in production payment systems.
