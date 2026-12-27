# Contributing (draft for a future public release)

Keep core local-first and dependency-light, with synthetic examples only. Do not
include actual trading strategies, accounts, restricted datasets, API keys,
private paths or real experiment outputs. Describe the reproducible problem,
proposed change and a minimal invented fixture. Run:
`python3 -m unittest discover -v` and `python3 examples/synthetic_demo.py`.

Schema/status semantics must fail closed for missing required inputs and
remain versioned; changes to the contract require tests and documentation.
No pull request should add trading execution, network services, or telemetry
to core. This document does not authorize submission or publication.
