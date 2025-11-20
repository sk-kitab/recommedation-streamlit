import json
from pathlib import Path

from supabase import create_client, Client

from modules.env_utils import require_env

# Supabase connection (kept consistent with supabase_upload_description_embeddings.py)
SUPABASE_URL = require_env("SUPABASE_URL")
SUPABASE_KEY = require_env("SUPABASE_SERVICE_KEY")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)


def load_json(path: Path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    # Read all JSON files from embeddings_content_desc directory
    files = sorted(Path("embeddings_content_desc").glob("*.json"))
    print(f"Found {len(files)} files in embeddings_content_desc")

    updated = 0
    skipped = 0
    failed = 0

    for fp in files:
        try:
            item = load_json(fp)
            entity_id = item.get("id")
            description = item.get("description")

            if not entity_id or not description:
                print(f"Skip {fp.name}: missing 'id' or 'description'")
                skipped += 1
                continue

            # First try to update existing row by entity_id
            resp = (
                supabase.table("recommendations")
                .update({"description": description})
                .eq("entity_id", entity_id)
                .execute()
            )

            data = getattr(resp, "data", None)
            if data and len(data) > 0:
                updated += 1
                print(f"Updated description for {entity_id}")
                continue

            # If no existing row, upsert on entity_id (creates or updates)
            payload = {
                "entity_id": entity_id,
                "entity_type": "summary",
                "description": description,
            }
            resp2 = (
                supabase.table("recommendations")
                .upsert(payload, on_conflict="entity_id")
                .execute()
            )
            data2 = getattr(resp2, "data", None)
            if data2 is not None:
                updated += 1
                print(f"Upserted description for {entity_id}")
            else:
                failed += 1
                print(f"Failed to upsert for {entity_id}")

        except Exception as e:
            failed += 1
            print(f"Failed {fp.name}: {e}")

    print(f"Done. updated={updated} skipped={skipped} failed={failed}")


if __name__ == "__main__":
    main()