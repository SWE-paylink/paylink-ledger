# PayLink mock billers

Install from the project root:

```bash
python -m pip install flask requests
```

Run each server in a separate terminal:

```bash
python mock_billers/electroco_mock.py
python mock_billers/aquaco_mock.py
python mock_billers/topupnet_mock.py
```

## Endpoints

| Server | URL | Method | Body format |
|---|---|---|---|
| ElectroCo | `http://127.0.0.1:5001/inquire` and `/pay` | POST | JSON |
| AquaCo | `http://127.0.0.1:5002/inquire` and `/pay` | POST | XML |
| TopUpNet | `http://127.0.0.1:5003/inquire` and `/pay` | POST | JSON |

### ElectroCo test

```bash
curl -X POST http://127.0.0.1:5001/pay -H "Content-Type: application/json" -d '{"amount_piasters":12500}'
```

Success response has `status: success`, a transaction ID and a reference.
Use `{"mock_scenario":"reject"}` for rejection, or `{"mock_failure":true}` for
an intentional HTTP 500. `?fail=true` also triggers HTTP 500.

### AquaCo test

```bash
curl -X POST http://127.0.0.1:5002/pay -H "Content-Type: text/xml" -d '<pay><amount>125.00</amount></pay>'
```

Success XML uses `<code>0</code>`. Use
`<mock_scenario>reject</mock_scenario>` for error code `AQUA_002`, or
`<mock_failure>true</mock_failure>` for an intentional HTTP 500. `?fail=true`
also triggers HTTP 500.

### TopUpNet test

```bash
curl -X POST http://127.0.0.1:5003/pay -H "Content-Type: application/json" -d '{"callback_url":"http://127.0.0.1:5003/test-callback"}'
```

The first response is `pending`. About one second later the mock POSTs the final
`success` callback to the supplied local callback URL. For a rejected payment,
add `"mock_scenario":"reject"`; the callback then has `status: failed`.
For an intentional HTTP 500, use `"mock_failure":true` or `?fail=true`.

For this standalone test, `/test-callback` prints the callback in the TopUpNet
terminal. During integration, replace that URL with Payment Processing's actual
local callback route. The mock only sends callbacks to localhost and does not
contact real companies.

## Assumptions

- Paths and response fields match the adapters created earlier: `/inquire`, `/pay`,
  `status`, `message`, `transaction_id`, and `reference`.
- AquaCo response XML has `code`, `message`, and `transaction_id`; `0` means
  success and `AQUA_002` means rejection.
- `mock_scenario` and `mock_failure` are testing-only fields.
- Exact production biller schemas were not included in the project material, so
  these are agreed local mock contracts, not verified real-company APIs.
