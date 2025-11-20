import os
from supabase import create_client, Client

from modules.env_utils import require_env

# Updated Supabase connection with environment-provided credentials
SUPABASE_URL = require_env("SUPABASE_LEGACY_URL")
SUPABASE_KEY = require_env("SUPABASE_LEGACY_SERVICE_KEY")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

response = (
        supabase.table("summaries")
        .select("*")
        .execute()
    )
summary_data = response.data
summary_data


for sum in summary_data:
    summary_chap = (
            supabase.table("summary_chapters")
            .select("*")
            .eq("summary_id", sum['id'])
            .order("chapter")
            .execute()
        )
    chapters = summary_chap.data
    for chap in chapters:
        print(chap['title'])
        print(chap['content'])
        print("--------------------------------")