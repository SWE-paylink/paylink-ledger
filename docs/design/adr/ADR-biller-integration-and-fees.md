# ADR-P3 — Biller Integration and Fees

**Status:** Draft for team review. Person 4 assigns the final ADR number and collects team ADRs.

## Context

PayLink integrates ElectroCo (REST/JSON), AquaCo (SOAP-style XML over HTTP) and TopUpNet (REST/JSON with an asynchronous callback). The merged Biller Catalog supplies stable `biller_id` and `service_id` values. Fee rules include fixed, percentage, tiered and promotional waivers. Admins must be able to change fees and limits without redeploying.

The repository uses a Python/FastAPI modular monolith with SQLAlchemy and PostgreSQL. The current `main` branch includes Accounts, Ledger, Biller Catalog, Biller Integration adapters, Fees strategy code, RabbitMQ and Notifications. A Payment Processing/`payments` module and callback route are not yet present on this snapshot.

## Decision 1 — isolate biller protocols with Adapter

**Option A: Call each biller API directly from Payment Processing.** This initially has fewer classes, but mixes REST/JSON, XML parsing, signing, timeout handling and biller-specific failure rules into the payment flow.

**Option B: One adapter per biller behind `BillerAdapter` (chosen).** The payment flow uses one common `inquire()`/`pay()` interface. Each adapter translates its biller's protocol into `BillerResponse`. The trade-off is maintaining a shared response that can represent success, failure and pending results without losing transaction references.

## Decision 2 — select adapters through Factory

**Option A: Put biller-name conditionals in the caller.** Simple for one biller, but callers become coupled to concrete implementations and selection logic can be duplicated.

**Option B: Use `AdapterFactory` with an injected mapping (chosen).** The factory stays independent of concrete adapters; the composition root provides the mapping. A new biller requires its adapter and one registration/configuration entry. The limitation is that a real shared composition root still needs to be wired by the integrator.

## Decision 3 — use Strategy and database-backed configuration for fees

**Option A: One hardcoded conditional calculator.** It is compact, but each new rule or fee change requires code modification and redeployment.

**Option B: Strategy classes plus database fee rules (chosen).** `FeeStrategy` separates fixed, percentage and tiered calculations. `FeeRule` and `Promotion` records store runtime values in PostgreSQL. `DatabaseFeeCalculator` reloads the current configuration on each calculation. The trade-off is that Payment Processing must call this database-backed calculator; the existing hardcoded `FeeCalculator` remains a tested baseline but does not see admin changes.

## Decision 4 — store payment limits as effective-dated policies

**Option A: Keep payment limits in constants/environment variables.** Easy to read, but an administrator cannot change them at runtime.

**Option B: Store the limits in `payment_limit_policies` (chosen).** A policy records the single-payment minimum/maximum and BASIC/VERIFIED daily limits with effective dates. The payment-processing caller selects the policy for an account and applies it to the payment. The trade-off is that P2 must use `PaymentLimitPolicyService` and continue to own daily-spend aggregation.

## Decision 5 — calculate commission, but credit through Ledger

Commission is 40% of the service fee, not 40% of the bill amount. `CommissionService` prepares one commission record per payment using a unique `payment_id`. Actual credit to an agent wallet must use a public Ledger operation and share the successful payment transaction. The Fees module must not write directly to Ledger's private `_post()` method.

## Consequences and outstanding contracts

1. Fee rules reference the merged `biller_services.service_id`; promotions reference `billers.biller_id`.
2. Accounts already contain a nullable `policy_id`; the patch creates the policy table and FK. Person 1 should review the matching ORM change and decide whether new accounts receive the default policy ID immediately.
3. `commissions.agent_id` references the merged `agents` table. `commissions.payment_id` is unique but does not reference a payments table until Person 2 creates it.
4. `ledger_entries.commission_id` receives a database FK in the migration; the matching ORM change and public commission-credit operation need Person 1's review.
5. Payment Processing must use `DatabaseFeeCalculator` and `PaymentLimitPolicyService`; otherwise the new settings are stored but won't affect live payments.
6. Persistent TopUpNet callback deduplication and state changes belong to Person 2. The adapter only translates callback data.
7. Admin endpoints use `actor_id` and `reason` for audit logging, matching the existing catalog approach. Authentication/authorization is not implemented in the current application; these routes must not be described as production-secured.
8. The project brief leaves the exact ElectroCo V2 field names and signature algorithm unspecified. `amount_piasters` and `X-Signature` are implementation hooks pending confirmation, not a verified external contract.

## Rejected alternatives

- Direct biller API calls in Payment Processing were rejected because they couple the state machine to provider protocols.
- In-memory fee/limit settings were rejected because processes or replicas could disagree and settings would not persist.
- Commission wallet credit inside the Fees module was rejected because all wallet postings must go through Ledger.

## Review checklist

- [ ] Person 1 approves the Account and Ledger ORM FK changes and supplies the public commission-credit operation.
- [ ] Person 2 supplies the payment and callback contracts and switches payment processing to the DB-backed fee/limit services.
- [ ] Person 4 integrates the mock biller containers and includes this contribution in the ADR set.
- [ ] The team confirms `ROUND_HALF_UP` and the final commission rounding point.


# ADR-P3 addendum — TopUpNet callback idempotency

P3 provides a database-backed idempotency guard in `app/biller_integration/callback_idempotency.py`. The guard uses a unique `paylink_reference` receipt, records duplicate deliveries, and invokes the supplied handler only for the first terminal callback.

The callback receipt and the payment/ledger handler must share the same SQLAlchemy Session and transaction. A handler failure rolls back the receipt so the provider can retry. The helper returns `True` only after the first callback has been applied and committed; it returns `False` for duplicates.

P2 owns the callback HTTP endpoint and must integrate the helper with its Payment state transition and Ledger hold settlement. P2 should publish `PaymentCompleted` or `PaymentFailed` only after the helper returns `True`. Publishing events from inside the handler is not allowed because an eventual transaction rollback must not leave a notification for a payment change that did not commit.

The current key assumption is one terminal TopUpNet callback per PayLink payment, identified by `paylink_reference`. If the real TopUpNet contract supplies a dedicated immutable callback/event ID, the team should use that provider ID as the idempotency key while retaining `paylink_reference` for payment lookup.

