# Person 3 pattern notes — Biller Integration and Fees

**Status:** Technical draft. Add the exact AI prompt/answer evidence from your real work before submission.

## 1. Adapter — `app/biller_integration/adapters/`

**Problem.** ElectroCo uses REST/JSON, AquaCo uses SOAP-style XML over HTTP, and TopUpNet uses REST/JSON with an asynchronous callback. Payment Processing should not parse these protocols itself.

**Before.** The alternative is to place provider-specific URL construction, JSON/XML parsing, signing and error handling inside the payment flow. This describes the design problem; it is not a claim that a specific earlier commit contained all those branches.

**Pattern.** `BillerAdapter` defines `inquire()` and `pay()`. `ElectroCoAdapter`, `AquaCoAdapter` and `TopUpNetAdapter` implement that contract and return the shared `BillerResponse`.

**Trade-offs.** Adapter isolates provider changes and lets callers handle one response type. The response contract must still preserve `SUCCESS`, `FAILURE`, `PENDING`, transaction IDs and references. Callback delivery and duplicate protection remain a separate Payment Processing concern.

**Final code locations.** `app/biller_integration/interfaces/biller_adapter.py`, `app/biller_integration/schemas/biller_responses.py`, and the three files under `app/biller_integration/adapters/`.

## 2. Factory — `app/biller_integration/factory/`

**Problem.** Callers must select the correct biller implementation without scattering `if/elif` checks.

**Before.** Each caller could instantiate concrete adapters directly and duplicate provider-name conditions. This is the design alternative, not an assertion that a particular old commit contained it.

**Pattern.** `AdapterFactory` receives a dictionary mapping biller names to adapter instances; `get_adapter()` returns the selected adapter and raises a clear error for an unknown name.

**Trade-offs.** A new adapter can be added by constructing it and adding one registration/configuration entry; the factory class and payment caller do not change. The application composition root still needs to build this mapping.

**Final code locations.** `app/biller_integration/factory/adapter_factory.py` and `tests/biller_integration/test_factory_extensibility.py`.

## 3. Strategy — `app/fees/`

**Problem.** Fixed, percentage, tiered and promotion fees have different calculation rules.

**Before.** A single conditional function could contain every rule. This creates more branching as services and fee types are added.

**Pattern.** `FeeStrategy` is the common interface. `FixedFeeStrategy`, `PercentageFeeStrategy`, `TieredFeeStrategy` and `ZeroFeeStrategy` implement the calculations; `FeeCalculator` selects the original built-in rules. The new `DatabaseFeeCalculator` reads the currently active `FeeRule` and promotion from PostgreSQL.

**Trade-offs.** Calculation logic is separated and admin changes persist without redeploying. Payment Processing must call `DatabaseFeeCalculator` for persisted admin changes to affect actual payments; leaving the caller on the original `FeeCalculator` would continue using hardcoded defaults.

**Final code locations.** `app/fees/strategies.py`, `app/fees/models.py`, `app/fees/service.py`, and `tests/test_fee_calculator.py` / `tests/test_fee_configuration.py`.

## AI critique evidence to complete

The assignment grades your judgement, not a generated pattern description. For each pattern, paste the actual prompt and describe the real first AI answer. Record what you rejected or changed and why. Do not invent a prior-code example, prompt, model answer, or verdict.
