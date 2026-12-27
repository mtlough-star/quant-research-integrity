# Case study: recognizing recorded holdout exposure

Independent quantitative research often reserves a later observation window for
confirmation. A renamed dataset or copied extract can still represent the same
underlying observations. This synthetic example asks whether the *declared*
experiment and recorded exposure history are consistent with that reservation.

## Run it

From the repository root, with Python 3.11+:

```sh
python3 examples/holdout_case_study.py
```

The example needs no data, account, installation, or external service.
Its timestamps, dataset IDs and completeness objective are invented.

## What changes in each scenario?

The development interval is January 2020 and confirmation is February 2020.
Intervals are half-open: January ends exactly where February begins.
The registry explicitly maps `invented-copy` to `invented-series`.

| Scenario | Expected | Why |
|---|---|---|
| Complete attestation with empty event history | PASS | No recorded overlap under that attestation |
| Known prior access via the alias on February 10 | FAIL | The recorded access overlaps the protected window |
| Same record with unknown provenance | UNVERIFIED | The event cannot be resolved with confidence |
| No history supplied | UNVERIFIED | Missing exposure evidence |
| Known access ending exactly February 1 | PASS | The half-open intervals do not overlap |

The script verifies both result statuses and reason codes for each case. It
checks exposure only; the full readiness gate additionally requires the trusted
protocol, registry, history and manifest digests and artifact verification.

## What the researcher should do

- A FAIL signals a recorded violation: do not label the affected interval
  independent confirmation.
- UNVERIFIED is not evidence of independence; resolve the missing history or
  provenance before claiming it.
- PASS means the supplied declarations and records satisfy this check. It
  cannot discover unrecorded access, false attestations, unregistered aliases,
  feature leakage or look-ahead bias.

Real records and digest receipts should remain in independently trusted custody.
Do not regenerate expected digests from suspect files merely to obtain PASS.
See [usage](USAGE.md) and [limitations](LIMITATIONS.md).

This is a methodological software example, not a strategy, dataset, backtest,
trade recommendation or claim of investment performance.
