"""The Atheris harness's property under Hypothesis: arbitrary bytes as an answer body."""

from __future__ import annotations

from hypothesis import example, given
from hypothesis import strategies as st

from fuzz_target import check


@given(st.binary(max_size=2048))
@example(b"")
@example(b"null")
@example(b"[]")
@example(b'{"error": {"code": 1e999}}')
@example(b'{"transcripts": [{}], "next_cursor": 5}')
@example(b"\xff\xfe{")
def test_any_body_is_a_value_or_a_hushscript_error(data: bytes) -> None:
    check(data)
