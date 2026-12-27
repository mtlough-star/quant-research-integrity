# Contributing

Keep core local-first and dependency-light, with synthetic examples only. Do not
include actual trading strategies, accounts, restricted datasets, API keys,
private paths or real experiment outputs. Describe the reproducible problem,
proposed change and a minimal invented fixture. Run:

- `python3 -m unittest discover -v`
- `python3 examples/synthetic_demo.py`
- `python3 examples/cli_walkthrough.py`
- `python3 examples/holdout_case_study.py`

Use the issue templates for non-security bugs or feature proposals. Review the
[roadmap](ROADMAP.md) for proposed work.

Schema/status semantics must fail closed for missing required inputs and
remain versioned; changes to the contract require tests and documentation.
No pull request should add trading execution, network services, or telemetry
to core. For vulnerabilities, follow [SECURITY.md](SECURITY.md).
