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

## Where the guarantee ends

The phone must persist the attempt ID before sending. SQLite enforces a unique pair of store and attempt. The application reads the stored sale and amount in the same transaction and rejects mismatches. Try the test that opens separate database connections behind a thread barrier.

A different attempt ID can create another receipt. A real checkout also needs a reconciliation strategy for payment provider timeouts. This example only writes local receipts and never contacts a provider.

## Context

An independent teaching example with fictional data. [Read the walkthrough](https://vsean.dev/retry-receipt) · [Văn Sơn](https://vsean.dev/)
