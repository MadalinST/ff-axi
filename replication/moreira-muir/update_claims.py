"""Write claims.json from targets.csv and the pinned file manifest. No data is needed.

    uv run python replication/moreira-muir/update_claims.py

targets.csv is the source of truth: correct it there, with the page cited, never in claims.json.
"""

from __future__ import annotations

from pathlib import Path

from ff_axi.claims import render_claims

if __name__ == "__main__":
    path = Path(__file__).with_name("claims.json")
    path.write_text(render_claims(), encoding="utf-8")
    print(f"updated {path}")
