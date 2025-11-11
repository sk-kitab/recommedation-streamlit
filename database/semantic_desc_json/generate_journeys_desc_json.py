from __future__ import annotations

import csv
import json
import sys
from pathlib import Path


def generate_journeys_desc() -> None:
    """
    Read rows from database/tables/journeys_rows.csv and write JSON files to
    database/semantic_desc_json/journeys_desc.

    Field mapping:
    - id <- csv id
    - title <- csv title
    - category <- csv category
    - author <- literal "kitab"
    - tagline <- csv tagline
    - content <- text from database/content/journeys/{id}.txt
    - created_at <- csv created_at
    - cover_page <- csv cover_page
    - description <- text from database/semantic_desc.txt/journeys/{id}.txt

    If content or description file is missing: print a message and skip that row.
    """

    # Locate paths relative to the database directory
    db_dir = Path(__file__).resolve().parent.parent

    csv_path = db_dir / "tables" / "journeys_rows.csv"
    content_dir = db_dir / "content" / "journeys"
    desc_dir = db_dir / "semantic_desc.txt" / "journeys"
    out_dir = db_dir / "semantic_desc_json" / "journeys_desc"

    # Ensure output directory exists
    out_dir.mkdir(parents=True, exist_ok=True)

    if not csv_path.exists():
        print(f"[ERROR] CSV not found: {csv_path}", file=sys.stderr)
        sys.exit(1)

    with csv_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        required_cols = [
            "id",
            "title",
            "category",
            "created_at",
            "cover_page",
            "tagline",
        ]
        missing_cols = [c for c in required_cols if c not in (reader.fieldnames or [])]
        if missing_cols:
            print(f"[ERROR] Missing required columns in CSV: {missing_cols}", file=sys.stderr)
            sys.exit(1)

        written = 0
        skipped = 0

        for row in reader:
            jid = (row.get("id") or "").strip()
            if not jid:
                print("[SKIP] Empty id encountered; skipping row")
                skipped += 1
                continue

            content_file = content_dir / f"{jid}.txt"
            if not content_file.exists():
                print(f"[SKIP] Content file missing: {content_file}")
                skipped += 1
                continue

            desc_file = desc_dir / f"{jid}.txt"
            if not desc_file.exists():
                print(f"[SKIP] Description file missing: {desc_file}")
                skipped += 1
                continue

            # Read content and description text
            content_text = content_file.read_text(encoding="utf-8").strip()
            description_text = desc_file.read_text(encoding="utf-8").strip()

            payload = {
                "id": jid,
                "title": (row.get("title") or "").strip(),
                "category": (row.get("category") or "").strip(),
                "author": "kitab",
                "tagline": (row.get("tagline") or "").strip(),
                "content": content_text,
                "created_at": (row.get("created_at") or "").strip(),
                "cover_page": (row.get("cover_page") or "").strip(),
                "description": description_text,
            }

            out_file = out_dir / f"{jid}.json"
            with out_file.open("w", encoding="utf-8") as of:
                json.dump(payload, of, ensure_ascii=False, indent=2)

            written += 1

    print(f"[DONE] Journeys written: {written}, Skipped: {skipped}")


if __name__ == "__main__":
    generate_journeys_desc()