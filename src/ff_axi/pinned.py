"""Pinned, checksum-verified archive copies of Ken French files.

The French library rewrites history at every CRSP release, so a replication of
a published table needs the files of its time. Each file is one exact Wayback
Machine capture, identified by SHA-256. The hash is checked on every use, on
the same bytes that are then parsed. There is no fallback to another vintage.
"""

from __future__ import annotations

import hashlib
import http.client
import io
import os
import re
import tempfile
import time
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

from .data import DailyTable, Table, cache_dir, parse_csv, parse_daily_csv
from .errors import EXIT_DATA, AxiError, download_reason

_FTP = "http://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp"


@dataclass(frozen=True)
class PinnedFile:
    id: str
    # CRSP release in a French file's header;
    # checked after parsing
    vintage: str
    frequency: str  # "daily" or "monthly"
    url: str
    sha256: str

    @property
    def filename(self) -> str:
        stamp = self.url.split("/web/")[-1][:14] if "/web/" in self.url else "local"
        return f"{stamp}_{self.url.rsplit('/', 1)[-1]}"


def _wayback(
    id: str, vintage: str, frequency: str, stamp: str, name: str, sha256: str
) -> tuple[str, PinnedFile]:
    url = f"https://web.archive.org/web/{stamp}id_/{_FTP}/{name}.zip"
    return id, PinnedFile(id, vintage, frequency, url, sha256)


_FF3 = "F-F_Research_Data_Factors"
_MOM = "F-F_Momentum_Factor"
_FF5 = "F-F_Research_Data_5_Factors_2x3"

# fmt: off
PINNED: dict[str, PinnedFile] = dict((
    # Autumn 2015 captures, CRSP 201509.
    _wayback("ff3_daily_201509", "201509", "daily", "20151120080654", f"{_FF3}_daily_CSV",
             "50c21aa85da2fadc46a5ea47be6df34545b3679e40dfd1a3054e61f1f6406e5e"),
    _wayback("ff3_monthly_201509", "201509", "monthly", "20151120083153", f"{_FF3}_CSV",
             "095f419829ac513de3a6f2e4cdf00cd2b664e51769523600693750c0612c5f81"),
    _wayback("mom_daily_201509", "201509", "daily", "20151117165912", f"{_MOM}_daily_CSV",
             "db3537b455b717a439e1fa9508f1a7fba16a2157bc6007c1db929130ead5cf37"),
    _wayback("mom_monthly_201509", "201509", "monthly", "20151117213821", f"{_MOM}_CSV",
             "53b1dfba3f3fccd47203002a51fc9fcc6c86aa5b3715ab5c6c2c921dc41ade5f"),
    _wayback("ff5_daily_201509", "201509", "daily", "20151120060155", f"{_FF5}_daily_CSV",
             "ac06bfb424ceda48748c08eedcf4367500a1d6292b6a6db77f8554a5e734b08b"),
    _wayback("ff5_monthly_201509", "201509", "monthly", "20151120080628", f"{_FF5}_CSV",
             "970da258f5d9cbd840940f340533b1a2bbc7155d985e7973c551fc02f0c46a2c"),
    # March 2016 captures, CRSP 201601. Used by the convention search and --vintages.
    # No 201601 capture of the daily five-factor file exists.
    _wayback("ff3_daily_201601", "201601", "daily", "20160315135925", f"{_FF3}_daily_CSV",
             "74ea2f53148178ffec0a7838adaaa4599c0815b4641bd35160e0b445eaa0cc33"),
    _wayback("ff3_monthly_201601", "201601", "monthly", "20160315142409", f"{_FF3}_TXT",
             "25fba0e90e733e614f7c4338da837b39efc374cec2c6224a4e01eedf66171e5c"),
    _wayback("mom_daily_201601", "201601", "daily", "20160315134524", f"{_MOM}_daily_CSV",
             "fbd089aaefafe6f0bd18d0b992e104993fb44a669fff6b6487a415a2fd99a458"),
    _wayback("mom_monthly_201601", "201601", "monthly", "20160315160935", f"{_MOM}_CSV",
             "4efca487fe5cfdbd20d29c21f144bef5e69f656ee0c0fd69417a99852ef0d3b1"),
    _wayback("ff5_monthly_201601", "201601", "monthly", "20160315135738", f"{_FF5}_CSV",
             "593f2ba236ab19507c9c269d52cf28178c29e22d7af085284efac0c606114438"),
    # Summer 2014 captures, CRSP 201406. They end before the paper's sample, so
    # they only measure how much a French revision moves Table I. No five-factor files.
    _wayback("ff3_daily_201406", "201406", "daily", "20140827010427", f"{_FF3}_daily",
             "605054f3fb5d967166490747f77d4dc51bc011cd275ade7552f57208e962385b"),
    _wayback("ff3_monthly_201406", "201406", "monthly", "20140816081752", _FF3,
             "896ba7520f494d1f542cb92e314db0cc7c521d58594ba3d6a912dbe3e469be8e"),
    _wayback("mom_daily_201406", "201406", "daily", "20140908112823", f"{_MOM}_daily",
             "81ca9015191d643eed7e07f1673def58909f971e95295c7e983f06c0ad17b967"),
    _wayback("mom_monthly_201406", "201406", "monthly", "20140908110708", _MOM,
             "83b2d4a8959b7a1e7e4fbfaf50d2160138ee6d857af850786ecbf1d4692b2b76"),
    # August 2024 captures, CRSP 202406: before French moved from CRSP's legacy (FIZ)
    # files to the new (CIZ) format in January 2025. Used by --vintages only.
    _wayback("ff3_daily_202406", "202406", "daily", "20240810214423", f"{_FF3}_daily_CSV",
             "f384e5577d47eea362e5686c1b55c04995ae87c672d9ab101acd55a6a5def238"),
    _wayback("ff3_monthly_202406", "202406", "monthly", "20240810214237", f"{_FF3}_CSV",
             "066e491bd6e37f8638935e2b2cefe213b0fb785a317f4cdfcf8763af6d8563d5"),
    _wayback("mom_daily_202406", "202406", "daily", "20240810214407", f"{_MOM}_daily_CSV",
             "19c1ac08ce061d5af8acdcefe2b1265b72a068e2554b36d226a7193e4140838f"),
    _wayback("mom_monthly_202406", "202406", "monthly", "20240810214437", f"{_MOM}_CSV",
             "14b54eb6f0b383ed0a60945f65904c67724961ce144a965aac5ad43122cd622a"),
    _wayback("ff5_daily_202406", "202406", "daily", "20240810214241", f"{_FF5}_daily_CSV",
             "1f385d088b178db96ffb060b30bf73a02869f93186f8ca36ca80eae2bfc4a7c7"),
    _wayback("ff5_monthly_202406", "202406", "monthly", "20240810214405", f"{_FF5}_CSV",
             "4938b8e7a569c6a94c2d34613f14f6ebfe2a3100d447036eaab612442abe2a49"),
    # Robert Shiller's price-earnings ratio (CAPE), for Figure 5 only. `vintage` is the last
    # month of the series, in the first capture that covers the paper's sample.
    ("shiller_cape_201505", PinnedFile(
        "shiller_cape_201505", "201505", "monthly",
        "https://web.archive.org/web/20150531062120id_/"
        "http://www.econ.yale.edu/%7eshiller/data/ie_data.xls",
        "8d277dfe8796d83639c1e7c56ead89e0e3aa3b658df8bd7224452e28f30ef968")),
))
# fmt: on


def pinned_dir() -> Path:
    """Separate from the current-vintage files, which --refresh may replace."""
    return cache_dir() / "pinned"


def pinned_path(pin: PinnedFile) -> Path:
    return pinned_dir() / pin.filename


def _fetch(url: str, attempts: int = 4) -> bytes:
    """Download with retries: the archive often throttles or drops connections."""
    request = urllib.request.Request(url, headers={"User-Agent": "ff-axi"})
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(request, timeout=90) as resp:
                return resp.read()
        except (OSError, http.client.HTTPException, ValueError) as exc:
            if attempt == attempts - 1 or not url.startswith("http"):
                raise AxiError(
                    "download_failed",
                    f"could not download pinned file {url}: {download_reason(exc)}",
                    EXIT_DATA,
                    help=["check the network connection and retry; no other vintage is used"],
                ) from exc
            time.sleep(5 * 2**attempt)
    raise AssertionError("unreachable")


def _verify(pin: PinnedFile, payload: bytes, where: str, help: str) -> None:
    got = hashlib.sha256(payload).hexdigest()
    if got != pin.sha256:
        raise AxiError(
            "checksum_mismatch",
            f"pinned file {pin.id} {where}: expected SHA-256 {pin.sha256}, got {got}",
            EXIT_DATA,
            help=[help, "ff-axi never falls back to an unverified file or another vintage"],
        )


def pinned_bytes(pin: PinnedFile, refresh: bool = False) -> bytes:
    """Return the verified bytes of a pinned file, downloading it if not cached."""
    target = pinned_path(pin)
    if target.exists() and not refresh:
        payload = target.read_bytes()
        _verify(
            pin, payload, f"at {target}", "run again with --refresh to download the pinned file"
        )
        return payload
    payload = _fetch(pin.url)
    _verify(pin, payload, f"from {pin.url}", "retry later: the archive may have sent an error page")
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=target.parent, suffix=".part")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(payload)
        os.replace(tmp, target)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return payload


def txt_to_csv(text: str) -> str:
    """Turn the older whitespace-separated French layout into the CSV layout."""
    lines = text.splitlines()
    first = next((i for i, ln in enumerate(lines) if re.match(r"^\d{6}(\d\d)?\s", ln)), None)
    head = None
    if first is not None:
        head = next((i for i in range(first - 1, -1, -1) if lines[i].strip()), None)
    if first is None or head is None:
        raise AxiError("parse_error", "no data block found in text file", EXIT_DATA)
    body = [",".join(ln.split()) for ln in lines[first:]]
    return "\n".join([*lines[:head], "," + ",".join(lines[head].split()), *body])


def _text(pin: PinnedFile, payload: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(payload)) as zf:
            names = [n for n in zf.namelist() if n.lower().endswith((".csv", ".txt"))]
            if len(names) != 1:
                raise AxiError(
                    "bad_archive", f"{pin.id}: expected one data file, found {names}", EXIT_DATA
                )
            text = zf.read(names[0]).decode("latin-1")
    except zipfile.BadZipFile as exc:
        raise AxiError("bad_archive", f"{pin.id} is not a valid zip file", EXIT_DATA) from exc
    return txt_to_csv(text) if names[0].lower().endswith(".txt") else text


def check_vintage(pin: PinnedFile, vintage: str) -> None:
    if vintage != pin.vintage:
        raise AxiError(
            "vintage_mismatch",
            f"{pin.id}: header says vintage {vintage}, manifest says {pin.vintage}",
            EXIT_DATA,
        )


def load_daily(pin: PinnedFile, refresh: bool = False) -> DailyTable:
    table = parse_daily_csv(_text(pin, pinned_bytes(pin, refresh)))
    check_vintage(pin, table.vintage)
    return table


def load_monthly(pin: PinnedFile, refresh: bool = False) -> Table:
    table = parse_csv(_text(pin, pinned_bytes(pin, refresh)))
    check_vintage(pin, table.vintage)
    return table
