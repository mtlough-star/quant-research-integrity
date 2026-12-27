# Quant Research Integrity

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

## Quickstart

Python 3.11+ target. Verified on Linux x86_64 with Python 3.12 and 3.13,
and an Intel Mac with macOS 15.8.1 and Python 3.13.15. Safe descriptor
operations are required for file verification. Other configurations remain
subject to verification.

Clone the repository and run the synthetic verification suite:

    git clone https://github.com/mtlough-star/quant-research-integrity.git
    cd quant-research-integrity


    python3 -m unittest discover -v
    python3 examples/synthetic_demo.py
    python3 examples/cli_walkthrough.py
    python3 -m quant_research_integrity --help

Optional install in a fresh virtual environment using locally installed
setuptools (77.0.3 or newer) and wheel:

    python3 -m pip install --no-index --no-deps --no-build-isolation .

Once installed, run `quant-integrity --help`.

The examples use invented fixtures only. They demonstrate the distinction
between a matching declaration, missing trust evidence and changed inputs.
See [usage](docs/USAGE.md), [limitations](docs/LIMITATIONS.md), and
[testing](docs/TESTING.md).

## Status

v0.1.2 is an initial alpha source release. The distribution is not published
to PyPI. Feedback and contributions using synthetic examples are welcome.
Distribution: `quant-research-integrity`; module: `quant_research_integrity`;
CLI: `quant-integrity`.

## License

[MIT](LICENSE). This license applies to this standalone toolkit and its
associated documentation, not to unrelated research, data, or strategies.
