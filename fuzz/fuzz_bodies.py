"""Atheris harness for the response mappers and the error parser.

Run it on Python 3.14 with `uv sync --group fuzz`, then
`PYTHONPATH=src python fuzz/fuzz_bodies.py -max_total_time=60`. The same property runs under
Hypothesis in tests/test_fuzz_target.py, so the unit tests need no fuzzer.
"""

import sys

import atheris

with atheris.instrument_imports():
    from fuzz_target import check

atheris.Setup(sys.argv, check)
atheris.Fuzz()
