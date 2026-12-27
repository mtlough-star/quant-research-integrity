# Development verification

The test suite is standard-library unittest (no pytest installation required).
Run from a source checkout: `python3 -m unittest discover -v`.
Run the synthetic demonstration with `python3 examples/synthetic_demo.py`.
Run the complete CLI walkthrough with `python3 examples/cli_walkthrough.py`.
All are local software tests, not backtests.

An additional development check runs the unit suite under a Python audit hook
rejecting socket connect, DNS lookups, socket bind/sendto, subprocess creation
and os.system. The regression that explicitly spawns a CLI process to test a
named pipe is exercised in the regular suite, not inside that restricted run. This is an additional control for these tests, not a general
sandbox. Build a wheel offline with locally installed setuptools (77.0.3 or newer) and wheel
using `python3 -m pip wheel --no-index --no-deps --no-build-isolation .`.
Install the wheel in a fresh virtual environment without dependencies and
exercise its console entry point. No private research is needed for any check.

## Verified platform results

Local v0.1.2 tests passed on Linux x86_64 Python 3.12/3.13 and the owner
reported full archive verification on Intel macOS 15.8.1 / Python 3.13.15.

The [initial hosted run](https://github.com/mtlough-star/quant-research-integrity/actions/runs/52124101217)
tested commit `09a456dad89f502a43c07fe06158f58d6db9a83b` (tag v0.1.2).
Each successful job passed the unit suite and both original demonstrations.

| Runner | 3.11 | 3.12 | 3.13 |
|---|---|---|---|
| ubuntu-24.04 | PASS | PASS | PASS |
| macos-15-intel | Pending | PASS | PASS |
| macos-15 (ARM) | Pending | Pending | Pending |

Snapshot: 2026-12-27. Pending means not yet verified in the hosted run; see
the linked run for live results. Source changes after the tag require their own
verification. Windows is not claimed as supported. Runtime file verification
requires safe descriptor operations; unsupported platforms return an
operational error rather than weakening these checks.

Run the separate alias/holdout tutorial with
`python3 examples/holdout_case_study.py`. It is not part of the tagged release
or the initial hosted run.
