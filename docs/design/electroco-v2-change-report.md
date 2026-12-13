# ElectroCo API V2 change report — Person 3

**Status:** Partial implementation; external field/signing contract still needs confirmation.

The brief says ElectroCo V2 changes request field names, moves amounts from EGP to piasters and requires each request to be signed. It does not specify the exact new field names, signing algorithm, key format/source, canonical signing bytes, or header name.

## Current implementation surface

| File | Responsibility | Verification |
|---|---|---|
| `app/biller_integration/adapters/electroco_adapter.py` | Converts Decimal EGP `amount` to integer `amount_piasters`; calls injected `signer(payload)` and sends the result in `X-Signature`. | The adapter code implements this hook. `amount_piasters` and `X-Signature` are still assumptions until the API contract is confirmed. |
| `tests/biller_integration/test_electroco.py` | Verifies `125.00 EGP` becomes `12500` piasters and that the injected signature is sent. | Mocked unit test only; it does not verify an external signing algorithm. |
| `mock_billers/electroco_mock.py` | Local REST/JSON server for success, rejection and intentional failure. | It simulates the adapter response; it does not validate a real signature. |

## What is not claimed

- The exact changed ElectroCo V2 field-name mapping is not yet verified against a provider/instructor contract.
- The signer callable is an injection point; no production HMAC/RSA algorithm or secret/key management is invented here.
- The mock server does not authenticate signatures.

## Final changed-files list

This list is the candidate V2 surface in the Person 3 branch, not a final V1-to-V2 diff. Before the final report, identify the agreed V1 baseline and run:

```bash
git diff --name-status <v1-baseline-commit>...HEAD
```

Then list only the exact files changed specifically for V2 and show that other modules were not changed for that request. General mock-server/dependency additions should be listed separately from the V2-only change.

## Confirmation required

Ask the instructor/team for the exact field names, signing algorithm, key source, canonicalization rule and signature header. Replace the assumptions in the adapter and tests only after that contract is known.
