from __future__ import annotations

import csv
import json
import sys
from pathlib import Path


def generate_bytes_desc() -> None:
    """
    Read rows from database/content/bytes_rows.csv and write JSON files to bytes_desc.

    Field mapping:
    - id <- source_id
    - title <- title
    - category <- category
    - author <- author
    - tagline <- empty string
    - content <- content
    - created_at <- created_at
    - cover_page <- cover_page
    - description <- text from database/semantic_desc/bytes/{source_id}.txt

    If description file is missing: print a message and skip that row.
    """

    # Determine project root (modules/ is one level under root)
    root = Path(__file__).resolve().parent.parent

    csv_path = root / "database" / "content" / "bytes_rows.csv"
    desc_dir = root / "database" / "semantic_desc" / "bytes"
    out_dir = root / "bytes_desc"

    # Ensure output directory exists
    out_dir.mkdir(parents=True, exist_ok=True)

    if not csv_path.exists():
        print(f"[ERROR] CSV not found: {csv_path}", file=sys.stderr)
        sys.exit(1)

    # Read CSV
    with csv_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        required_cols = [
            "source_id",
            "title",
            "category",
            "author",
            "content",
            "created_at",
            "cover_page",
        ]
        missing_cols = [c for c in required_cols if c not in (reader.fieldnames or [])]
        if missing_cols:
            print(f"[ERROR] Missing required columns in CSV: {missing_cols}", file=sys.stderr)
            sys.exit(1)

        written = 0
        skipped = 0

        for row in reader:
            source_id = (row.get("source_id") or "").strip()
            if not source_id:
                print("[SKIP] Empty source_id encountered; skipping row")
                skipped += 1
                continue

            desc_file = desc_dir / f"{source_id}.txt"
            if not desc_file.exists():
                print(f"[SKIP] Description file missing: {desc_file}")
                skipped += 1
                continue

            # Read description text
            description = desc_file.read_text(encoding="utf-8").strip()

            payload = {
                "id": source_id,
                "title": (row.get("title") or "").strip(),
                "category": (row.get("category") or "").strip(),
                "author": (row.get("author") or "").strip(),
                "tagline": "",
                "content": (row.get("content") or "").strip(),
                "created_at": (row.get("created_at") or "").strip(),
                "cover_page": (row.get("cover_page") or "").strip(),
                "description": description,
            }

            out_file = out_dir / f"{source_id}.json"
            with out_file.open("w", encoding="utf-8") as of:
                json.dump(payload, of, ensure_ascii=False, indent=2)

            written += 1

    print(f"[DONE] Written: {written}, Skipped: {skipped}")


if __name__ == "__main__":
    generate_bytes_desc()