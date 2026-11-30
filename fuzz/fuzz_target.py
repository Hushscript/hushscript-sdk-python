"""What the Atheris harness and the Hypothesis test share: whatever bytes arrive as the body of an
API answer, the SDK returns a value or raises a HushscriptError, and nothing else."""

from __future__ import annotations

from contextlib import suppress
from typing import TYPE_CHECKING, Final

import httpx

from hushscript import HushscriptError, Transcript
from hushscript._errors import raise_for_response
from hushscript._models import Job
from hushscript._redact import Credentials
from hushscript._response import parsed
from hushscript.resources.account import Account, Balance
from hushscript.resources.jobs import job_page
from hushscript.resources.transcripts import deleted_page, summary_page
from hushscript.transcribe.upload import parse_created, parse_plan

if TYPE_CHECKING:
    from collections.abc import Callable

CREDENTIALS: Final = Credentials(
    "hsr1:eu:pat." + "0123456789abcdef" * 2 + "." + "fedcba9876543210" * 4
)
JSON: Final = {"content-type": "application/json"}
REQUEST: Final = httpx.Request("GET", "https://api.test/v1/account")
MAPPERS: Final[tuple[Callable[[object], object], ...]] = (
    Account.from_body,
    Balance.from_account,
    Job.from_body,
    Transcript.from_api,
    summary_page,
    deleted_page,
    job_page,
    parse_created,
    parse_plan,
)
FAILURE_STATUSES: Final = (400, 401, 402, 403, 404, 409, 413, 429, 500, 503)


def check(data: bytes) -> None:
    success = httpx.Response(200, content=data, headers=JSON, request=REQUEST)
    for mapper in MAPPERS:
        with suppress(HushscriptError):
            parsed(success, CREDENTIALS, mapper)
    for status in FAILURE_STATUSES:
        failure = httpx.Response(status, content=data, headers=JSON, request=REQUEST)
        try:
            raise_for_response(failure, credentials=CREDENTIALS)
        except HushscriptError:
            continue
        message = f"a {status} answer raised nothing"
        raise AssertionError(message)
