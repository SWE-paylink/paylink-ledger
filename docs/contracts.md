\# PayLink – Module Contracts



\*\*Status:\*\* Draft – Pending Team Approval  

\*\*Architecture:\*\* Modular Monolith  

\*\*Backend:\*\* Python + FastAPI  

\*\*Database:\*\* PostgreSQL



\## 1. General Rules



\- All monetary values must use Python `Decimal`.

\- Database monetary columns use `NUMERIC(18,2)` as proposed in the existing money convention.

\- Never use `float` for money.

\- Currency is EGP.

\- Every money movement must be recorded in the ledger.

\- Wallet balances must be calculated from ledger entries, not overwritten directly.

\- Every money movement and admin action must be recorded in the audit log.

\- Database operations involving money must be atomic.



\## 2. Database Schema



We will use the existing ER diagram (`docs/design/er-diagram.puml`) as the starting point for the database schema.



The main tables are:



\### Accounts \& Wallet

\- `customers`

\- `accounts`

\- `agents`

\- `wallets`



\### Ledger

\- `top\_ups`

\- `ledger\_entries`



\### Biller Catalog

\- `billers`

\- `biller\_services`

\- `service\_input\_fields`

\- `bill\_inquiries`



\### Payment Processing

\- `payments`

\- `payment\_input\_values`

\- `holds`

\- `payment\_status\_history`



\### Fees \& Limits

\- `fee\_rules`

\- `promotions`

\- `commissions`

\- `payment\_limit\_policies`



\### Notifications \& Audit

\- `notifications`

\- `notification\_attempts`

\- `audit\_logs`



\### Settlement \& Reconciliation

\- `settlement\_files`

\- `settlement\_records`

\- `reconciliation\_reports`

\- `reconciliation\_items`



The detailed columns and relationships will follow the existing ER diagram and be confirmed by the team.



\## 3. Module Interfaces



\### 3.1 WalletService



Responsible for wallet and ledger operations.



Main methods:



\- `get\_balance(wallet\_id)`

\- `get\_history(wallet\_id)`

\- `top\_up(wallet\_id, amount, actor\_id)`

\- `hold(wallet\_id, amount, reference)`

\- `release(hold\_id)`

\- `charge(hold\_id)`

\- `refund(payment\_id, amount)`



Rules:

\- Reject zero or negative amounts.

\- Reject operations when the available balance is insufficient.

\- Do not allow the available balance to become negative.

\- Record every balance movement in the ledger.



\### 3.2 AuditService



Responsible for recording system and admin actions.



Main method:



`log(actor\_id, action, entity, entity\_id, reason=None, metadata=None)`



Each audit record should include:

\- Actor: who performed the action.

\- Action: what happened.

\- Entity: what was affected.

\- Entity ID: the affected record.

\- Timestamp: when it happened.

\- Reason: why it happened, when applicable.

\- Metadata: additional details, when needed.



\### 3.3 BillerAdapter



Responsible for communicating with billers.



Main methods:



\- `inquire(service\_id, customer\_inputs)`

\- `pay(payment\_data)`



Each biller will have an adapter that follows the same interface.



\### 3.4 FeeCalculator



Responsible for calculating service fees.



Main method:



`calculate(amount, service\_id, customer\_id=None)`



The result must use `Decimal`.



\## 4. Internal Events



Modules will communicate using the following business events.



\### PaymentCompleted



Sent when a payment is confirmed successfully.



Payload:

\- `payment\_id`

\- `customer\_id`

\- `amount`

\- `fee`

\- `total`

\- `timestamp`



\### PaymentFailed



Sent when a payment fails.



Payload:

\- `payment\_id`

\- `customer\_id`

\- `reason`

\- `timestamp`



\### PaymentUnknown



Sent when the biller response is unknown, for example after a timeout.



Payload:

\- `payment\_id`

\- `customer\_id`

\- `reference`

\- `reason`

\- `timestamp`



Notifications and Reconciliation modules can use these events.



\## 5. API Endpoints



The following endpoint names are proposed as the initial API contract.



\### Accounts

\- `POST /api/accounts/register`

\- `POST /api/accounts/{account\_id}/verify`



\### Wallet

\- `GET /api/wallets/{wallet\_id}/balance`

\- `GET /api/wallets/{wallet\_id}/history`

\- `POST /api/wallets/{wallet\_id}/top-up`



\### Biller Catalog

\- `GET /api/billers`

\- `GET /api/billers/{biller\_id}/services`

\- `GET /api/services/{service\_id}/fields`

\- `POST /api/admin/billers`

\- `PUT /api/admin/billers/{biller\_id}`

\- `PATCH /api/admin/billers/{biller\_id}/disable`

\- `POST /api/admin/services`

\- `PUT /api/admin/services/{service\_id}`

\- `PATCH /api/admin/services/{service\_id}/disable`



\### Payments

\- `POST /api/payments/inquire`

\- `POST /api/payments`

\- `GET /api/payments/{payment\_id}`

\- `GET /api/payments/reference/{reference}`



\## 6. Important Payment Rules



1\. Every payment must have a unique reference.

2\. Duplicate requests must not charge the customer twice.

3\. Money must be held before sending the payment to the biller.

4\. Successful payments finalize the hold.

5\. Failed payments release the hold.

6\. Unknown payments keep the money held until their status is resolved.

7\. Every financial movement must have an audit record.

8\. Money-related database operations must be atomic.



\## 7. Team Responsibilities



\- \*\*Person 1:\*\* Accounts, Wallet, Ledger, Biller Catalog and Audit Log.

\- \*\*Person 2:\*\* Payment Processing and Fraud Checks.

\- \*\*Person 3:\*\* Biller Integration, Fees and Commissions.

\- \*\*Person 4:\*\* Notifications, Reconciliation and Integration.



All team members should follow these contracts when implementing their modules.



\---



\*\*Note:\*\* This document is a starting draft. The team must review and approve the database details, interfaces, events and API endpoints before implementation.


## Refund requests (Person 1, FR-27)

A customer asks for a refund of a CHARGED payment; support approves or rejects it. Money moves only on approval.

| Method | Path | Body | Result |
|---|---|---|---|
| POST | /api/payments/{payment_id}/refund-requests | amount, reason, requested_by | 201, status PENDING |
| GET | /api/refund-requests?status=PENDING | none | list of requests |
| POST | /api/refund-requests/{refund_id}/approve | decided_by | 200, status APPROVED, REFUND ledger entry written |
| POST | /api/refund-requests/{refund_id}/reject | decided_by, reason | 200, status REJECTED, no money moved |

Rules:
- Only payments whose hold is CHARGED can be refunded.
- Refunded amount plus pending requests must not exceed the charged amount.
- Approving twice does not refund twice.
- Errors: 404 unknown payment or request, 409 rule broken or request already decided, 422 invalid amount.
- refund_requests.payment_id has no foreign key until the payments table exists.

## Biller Catalog (Person 1, FR-6 and FR-7)

Billers and their services are disabled, never deleted, so old payments can still point at them. Admin calls need `actor_id` (written to the audit log); there is no authentication yet.

| Method | Path | Body | Result |
|---|---|---|---|
| GET | /api/billers | none | ACTIVE billers |
| GET | /api/billers/{biller_id}/services | none | ACTIVE services with their input fields; 404 if the biller is disabled |
| GET | /api/services/{service_id}/fields | none | input fields; 404 if the service or its biller is disabled |
| POST | /api/admin/billers | name, actor_id | 201 |
| PUT | /api/admin/billers/{biller_id} | name, status (optional, ACTIVE re-enables), actor_id | 200 |
| PATCH | /api/admin/billers/{biller_id}/disable | actor_id, reason | 200, status DISABLED |
| POST | /api/admin/services | biller_id, name, min_amount, max_amount, fields[], actor_id | 201 |
| PUT | /api/admin/services/{service_id} | name, min_amount, max_amount (any of them), actor_id | 200 |
| PATCH | /api/admin/services/{service_id}/disable | actor_id, reason | 200, status DISABLED |

Rules:
- `min_amount <= max_amount`, both inside the system range 5 - 10,000 EGP (env `PAYLINK_MIN_PAYMENT` / `PAYLINK_MAX_PAYMENT`).
- `field_type` is TEXT, NUMBER or PHONE. A service name is unique inside its biller; a biller name is unique.
- Errors: 404 unknown or hidden biller/service, 409 duplicate name or already disabled, 422 invalid range or body.
- Audit actions: `biller.create`, `biller.update`, `biller.disable`, `service.create`, `service.update`, `service.disable`.
- Seeded by migration: ElectroCo (meter_number), AquaCo (account_number), TopUpNet (phone_number).

For Person 2 (Payment Processing), in `app.catalog.service.CatalogService`:
- `get_active_service(service_id)` returns the service only if it and its biller are ACTIVE (else `ServiceNotFoundError`).
- `validate_amount(service_id, amount)` raises `AmountOutOfRangeError` when the amount is outside the service min/max.
- `payments.service_id` should be a foreign key to `biller_services.service_id` (the table now exists).

## Audit log (Person 1, FR-20 and FR-25)

Every money movement and every admin action writes one `audit_logs` row in the same transaction as the change. Records are append-only: the ORM and a PostgreSQL trigger refuse UPDATE and DELETE.

`AuditService.log(actor_id, action, entity, entity_id, reason=None, metadata=None, commit=True, ledger_entry_id=None)`
- A financial record sets `ledger_entry_id` (unique: one audit record per ledger entry). `LedgerService` does this for every entry. Modules that post ledger entries must go through `LedgerService`.
- An admin or system record leaves `ledger_entry_id` empty. Use `"System"` as `actor_id` for automatic movements.

| Method | Path | Result |
|---|---|---|
| GET | /api/audit-logs | `{items, total, limit, offset}`, newest first |
| GET | /api/audit-logs/{id} | one record, 404 if unknown |
| GET | /api/audit-logs/ledger-coverage | `{total_entries, audited_entries, percentage, missing_entry_ids}` (NFR-5, must be 100.00) |

Filters of `GET /api/audit-logs` (all optional, combined with AND): `entity`, `entity_id`, `actor_id`, `action`, `payment_id`, `ledger_entry_id`, `date_from`, `date_to`, `limit` (1-200, default 50), `offset`.
- `payment_id` follows the ledger link, so one call returns the whole money history of a payment (hold, charge, refund). Person 2 can use it for FR-20 (full history of a payment).
- 422 for a bad `limit`, `offset`, id or when `date_from` is after `date_to`.

Differences from the first ER draft (decided in stage 6): `id` is an integer, `actor_id`, `entity` and `entity_id` are text, `reason` may be empty for system records, and old/new values live in `metadata` (JSON). The ER diagram was updated to match.


## Concurrency rules (Person 1, hard case #4, NFR-1)

Every operation that can spend or move money takes a PostgreSQL row lock first (`SELECT ... FOR UPDATE`) and keeps it until its own transaction ends. Two requests that touch the same row are therefore checked one after the other, never at the same time.

| Operation | Row locked | What the second request sees |
|---|---|---|
| `LedgerService.hold()` | the wallet | the balance after the first hold; `InsufficientFundsError` if it no longer covers the amount |
| `release()` / `charge()` | the hold | the new status; same target = no-op, other target = `InvalidHoldStateError` |
| `refund()` / approve a refund request | the hold | the refunds already written; `RefundError` if the total would exceed the charge |
| `RefundRequestService.request()` | the hold (`charged_hold(lock=True)`) | the pending requests already saved; `RefundError` if refunded + pending + new > charged |
| approve / reject a refund request | the request | the new status; repeating the same decision is a no-op |

Payment Processing (Person 2) must call `hold()` before calling the biller, and must treat `InsufficientFundsError` as the Rejected transition. It must not check the balance itself, because a check without the lock has the race this stage removes.

Lock order is always wallet, then hold, so no two operations wait for each other (no deadlock). Balances stay derived from the ledger; there is no balance column to lock or overwrite.
