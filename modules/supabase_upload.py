import os
from supabase import create_client, Client
import json
from pathlib import Path

from modules.env_utils import require_env

# Updated Supabase connection with environment-provided credentials
SUPABASE_URL = require_env("SUPABASE_URL")
SUPABASE_KEY = require_env("SUPABASE_SERVICE_KEY")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)


all_data = [
    json.load(open(f, "r", encoding="utf-8"))
    for f in Path("embeddings").glob("*.json")
]

for item in all_data:
    temp = {
        "entity_id": item["id"],
        "entity_type": "summary",
        "embeddings": item["embedding"]['vector'],
        "metadata": {
            "title": item["title"],
            "category": item["category"],
            "tagline": item["tagline"],
            "author": item["author"],
            "cover_page": item["cover_page"],
        }
    }
    response = (
    supabase.table("recommendations")
    .insert(temp)
    .execute()
    )
    # break