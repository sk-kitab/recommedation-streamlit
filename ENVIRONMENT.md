# Environment Variables

Create a `.env` file (already ignored by git) or export the variables below
before running any of the Streamlit or maintenance scripts. The helper
`modules/env_utils.require_env` automatically loads `.env` when `python-dotenv`
is available and raises a readable error when something is missing.

| Variable | Required by | Notes |
| --- | --- | --- |
| `SUPABASE_URL` | `app.py`, upload scripts | Base URL of the primary Supabase project |
| `SUPABASE_ANON_KEY` | `app.py` | Public/anon key used by the Streamlit UI |
| `SUPABASE_SERVICE_KEY` | Upload/maintenance scripts, notebooks | Service role key for the primary project |
| `SUPABASE_LEGACY_URL` | `modules/add_cover.py`, `modules/supabase_fetch.py` | Optional second Supabase project URL |
| `SUPABASE_LEGACY_SERVICE_KEY` | Same as above | Service role for the legacy project |
| `GOOGLE_API_KEY` | All Gemini/Gemini embedding scripts & notebooks | Google Generative AI key |

Example `.env` snippet:

```
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=...
SUPABASE_SERVICE_KEY=...
SUPABASE_LEGACY_URL=https://legacy.supabase.co
SUPABASE_LEGACY_SERVICE_KEY=...
GOOGLE_API_KEY=...
```

Rotate any credentials that were previously committed to git and re-deploy
after updating the environment.

