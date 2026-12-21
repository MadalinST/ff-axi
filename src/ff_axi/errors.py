"""Structured errors with stable exit codes."""

from __future__ import annotations

EXIT_RUNTIME = 1
EXIT_USAGE = 2
EXIT_NOT_FOUND = 3
EXIT_DATA = 4
EXIT_MISMATCH = 5  # replication ran, but some requested cell did not pass
EXIT_VINTAGE = 6  # a claim was checked on other files than it requires


def download_reason(exc: BaseException) -> str:
    """What went wrong with a download, without the text of the library underneath."""
    status = getattr(exc, "code", None)
    if isinstance(status, int):
        return f"the server answered HTTP {status}"
    return "the server could not be reached"


class AxiError(Exception):
    """An error that is rendered as a structured TOON block on stdout."""

    def __init__(
        self,
        code: str,
        message: str,
        exit_code: int,
        help: list[str] | None = None,
        valid: list[str] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.exit_code = exit_code
        self.help = help or []
        self.valid = valid
