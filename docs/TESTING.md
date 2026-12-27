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

Local v0.1.2 tests passed on Linux x86_64 Python 3.12/3.13 and the owner
reported a full archive verification PASS on Intel macOS 15.8.1 / Python
3.13.15. Python 3.11 and Apple Silicon remain unverified. The manual CI workflow covers Linux and both Intel and ARM macOS.
See repository Actions for actual run results; do not infer coverage from the matrix alone. Runtime
file verification requires safe descriptor operations; unsupported platforms
return an operational error rather than using an unsafe fallback.
