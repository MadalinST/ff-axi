"""Console entry point. A version probe is answered before numpy and the commands load."""

from __future__ import annotations

import sys

from . import __version__


def main() -> int:
    if sys.argv[1:] in (["-v"], ["-V"], ["--version"]):
        print(__version__)
        return 0
    from .cli import main as run

    return run()
