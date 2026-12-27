# Quant Research Integrity

[![Synthetic integrity tests](https://github.com/mtlough-star/quant-research-integrity/actions/workflows/ci.yml/badge.svg)](https://github.com/mtlough-star/quant-research-integrity/actions/workflows/ci.yml)

A local, engine-independent Python toolkit for research reproducibility and
integrity. Declare experiment protocols, freeze selected input files, check
declared holdout exposure against independently retained history, and validate
recorded experiment evidence.

## What it checks

- Strict experiment protocol structure, metrics, gates and required events.
- Explicit artifact inventories and SHA-256 fingerprints.
- Declared dataset identity, interval overlap and recorded prior exposure.
- Four independently retained readiness digests.
- Recorded event sequence, declared metrics, artifact hashes and trust receipts.

The toolkit distinguishes PASS, FAIL, UNVERIFIED and ERROR. A PASS reflects
only the declared checks and is not a guarantee of untouched data, absence of
look-ahead bias or successful execution. No broker, backtesting, trading,
market data, cloud integration, telemetry or runtime dependency.

## Five-minute quickstart

QRI targets Python 3.11+ on POSIX systems. No package installation or market
data is required for this source-checkout example.

```sh
git clone https://github.com/mtlough-star/quant-research-integrity.git
cd quant-research-integrity
python3 examples/holdout_case_study.py
```

The case study uses fictional observations and deliberately introduces a
recorded access to a reserved confirmation window through a dataset alias.
It expects PASS for the fully attested synthetic baseline, FAIL for the
recorded overlap, and UNVERIFIED for missing or unresolved evidence.
A PASS is conditional on the information supplied, not a proof of no leakage.

Next, run the full checks:

```sh
python3 -m unittest discover -v
python3 examples/synthetic_demo.py
python3 examples/cli_walkthrough.py
python3 -m quant_research_integrity --help
```

For optional installation in a fresh virtual environment with locally installed
setuptools (77.0.3 or newer) and wheel:

```sh
python3 -m pip install --no-index --no-deps --no-build-isolation .
quant-integrity --help
```

See [the case study](docs/HOLDOUT_CASE_STUDY.md), [usage](docs/USAGE.md),
[limitations](docs/LIMITATIONS.md), and the [verified platform matrix](docs/TESTING.md).
The CI badge reflects the manual workflow's latest run, not a security
certification or a guarantee for every commit.

## Status

v0.1.2 is an initial alpha source release. The distribution is not published
to PyPI. Feedback and contributions using synthetic examples are welcome.
See [the development roadmap](ROADMAP.md) and [contribution guide](CONTRIBUTING.md).
Distribution: `quant-research-integrity`; module: `quant_research_integrity`;
CLI: `quant-integrity`.

## License

[MIT](LICENSE). This license applies to this standalone toolkit and its
associated documentation, not to unrelated research, data, or strategies.
