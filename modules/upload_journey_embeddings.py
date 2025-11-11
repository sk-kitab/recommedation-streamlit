import json
from pathlib import Path

from supabase import create_client, Client

# Supabase connection (mirrors modules/supabase_upload.py)
SUPABASE_URL = "https://kijxqpprmvywetklzhbg.supabase.co"
SUPABASE_KEY = (
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImtpanhxcHBybXZ5d2V0a2x6aGJnIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTg4Njk4NjMsImV4cCI6MjA3NDQ0NTg2M30.d6eKlbz3s3KaqbMbxYceUBUFep3VehNZKEOe0ayPF2I"
)

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)


def load_json(path: Path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    folder = input("Enter folder path containing JSON files: ").strip()
    base = Path(folder)
    if not base.is_dir():
        print(f"Provided path is not a directory: {folder}")
        return

    files = sorted(base.glob("*.json"))
    if not files:
        print(f"No JSON files found in {folder}")
        return

    inserted = 0
    skipped = 0
    failed = 0

    for fp in files:
        try:
            item = load_json(fp)

            # Validate required fields
            missing = []
            required_simple = [
                "id",
                "title",
                "category",
                "tagline",
                "author",
                "cover_page",
                "content",
                "description",
            ]

            for k in required_simple:
                if item.get(k) is None:
                    missing.append(k)

            vector = (item.get("embedding") or {}).get("vector")
            if not vector:
                missing.append("embedding.vector")

            if missing:
                print(f"Skip {fp.name}: missing {', '.join(missing)}")
                skipped += 1
                continue

            payload = {
                "entity_id": item["id"],
                "entity_type": "journeys",
                "embeddings": vector,
                "metadata": {
                    "title": item["title"],
                    "category": item["category"],
                    "tagline": item["tagline"],
                    "author": item["author"],
                    "cover_page": item["cover_page"],
                },
                "content": item["content"],
                "description_embedding": vector,
                "description": item["description"],
            }

            resp = supabase.table("recommendations").insert(payload).execute()
            data = getattr(resp, "data", None)
            if data is not None:
                inserted += 1
                print(f"Inserted journeys embedding for {item['id']} from {fp.name}")
            else:
                failed += 1
                print(f"Failed to insert for {item['id']} from {fp.name}")

        except Exception as e:
            failed += 1
            print(f"Failed {fp.name}: {e}")

    print(f"Done. inserted={inserted} skipped={skipped} failed={failed}")


if __name__ == "__main__":
    main()