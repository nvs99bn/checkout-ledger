# Checkout ledger

A cashier taps Pay. The server records the receipt, but the phone loses the response. This offline Python and SQLite example shows how the app can recover the original receipt after reconnecting.

## Run in under a minute

Python 3.10 or later. Standard library only. Run from the repository root.

```sh
python checkout.py
python -m unittest -v
```

## What to look for

| Request | Expected result |
| --- | --- |
| First attempt, response lost | One receipt is stored |
| Retry with the same store, attempt, sale and amount | The original receipt, with `created=False` |
| Same attempt with a different sale or amount | An explicit conflict |
| Four workers retry the same attempt | Only one insert succeeds |

## Try the HTTP API

Run `python ledger_api.py` in one terminal. In another, run this Python example twice.

```python
from urllib.request import Request, urlopen
data = b'{"store":"A","attempt":"42","sale":"7","amount":120000}'
req = Request("http://127.0.0.1:8766/checkout", data, {"Content-Type": "application/json"})
with urlopen(req) as response:
    print(response.status, response.read())
```

A fresh ledger returns 201 on the first call and 200 with the same receipt on retry. Changing the amount while keeping the same attempt returns 409. Restart the server to check that receipts survive in `demo.sqlite`.

- [Health](http://127.0.0.1:8766/health) checks that the receipts table is readable.
- [Metrics](http://127.0.0.1:8766/metrics) counts checkout outcomes by status since startup. Requests rejected before parsing are excluded.
- GitHub Actions runs the HTTP and concurrency tests on Python 3.10 and 3.13.

This demo binds to loopback and has no authentication. Use fictional data only. Keep it off public networks.

## Where the guarantee ends

The phone must persist the attempt ID before sending. SQLite enforces a unique pair of store and attempt. The application reads the stored sale and amount in the same transaction and rejects mismatches. Try the test that opens separate database connections behind a thread barrier.

A different attempt ID can create another receipt. A real checkout also needs a reconciliation strategy for payment provider timeouts. This example only writes local receipts and never contacts a provider.

## Context

An independent teaching example with fictional data. [Read the walkthrough](https://vsean.dev/retry-receipt) · [Văn Sơn](https://vsean.dev/)
