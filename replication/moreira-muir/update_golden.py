"""Record the reproduced values and input hashes (no raw data).

    uv run python replication/moreira-muir/update_golden.py

Run this only after a deliberate, explained change of method or inputs.
"""

from __future__ import annotations

import json
from pathlib import Path

from ff_axi.ballast import golden_ballast
from ff_axi.replicate import GOLDEN_GROUPS, golden_record
from ff_axi.sensitivity import golden_vintages

if __name__ == "__main__":
    for group in GOLDEN_GROUPS:
        golden = Path(__file__).with_name(f"golden_table_{group}.json")
        golden.write_text(json.dumps(golden_record(group), indent=1) + "\n", encoding="utf-8")
        print(f"updated {golden}")
    for name, record in (("vintages", golden_vintages), ("ballast", golden_ballast)):
        golden = Path(__file__).with_name(f"golden_table_I_{name}.json")
        golden.write_text(json.dumps(record(), indent=1) + "\n", encoding="utf-8")
        print(f"updated {golden}")
