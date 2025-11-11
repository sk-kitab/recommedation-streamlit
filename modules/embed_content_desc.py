import os
import sys
import json
import argparse
from typing import Any, Dict, List, Optional, Tuple

from dotenv import load_dotenv
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from google import genai
from google.genai import types


def load_env() -> None:
    # Load environment from .env if present
    load_dotenv()


def get_gemini_client() -> genai.Client:
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("GOOGLE_API_KEY is required")
    return genai.Client(api_key=api_key)


def safe_join_text(parts: List[Optional[str]]) -> str:
    cleaned: List[str] = []
    for p in parts:
        if p is None:
            continue
        s = str(p).strip()
        if s:
            cleaned.append(s)
    return "\n\n".join(cleaned)


class TransientError(Exception):
    pass


def prompt_for_directory(label: str, default: Optional[str] = None) -> str:
    """Prompt the user for a directory path, with an optional default.
    Returns the entered path or the default if input is empty.
    """
    prompt = f"Enter {label}"
    if default:
        prompt += f" [default: {default}]"
    prompt += ": "
    try:
        value = input(prompt).strip()
    except EOFError:
        # In case of non-interactive environment, fall back to default
        value = ""
    return value or (default or "")


@retry(reraise=True,
       stop=stop_after_attempt(5),
       wait=wait_exponential(multiplier=1, min=1, max=10),
       retry=retry_if_exception_type(TransientError))
def embed_text(client: genai.Client, text: str) -> List[float]:
    try:
        res = client.models.embed_content(
            model="gemini-embedding-001",
            contents=[text],
            config=types.EmbedContentConfig(
                task_type="SEMANTIC_SIMILARITY",
                output_dimensionality=1536,
            ),
        )
        if not res.embeddings:
            raise RuntimeError("No embeddings returned")
        # google-genai returns objects with .values
        return list(res.embeddings[0].values)
    except Exception as e:
        msg = str(e).lower()
        if any(k in msg for k in ["timeout", "temporar", "connection", "rate", "quota", "unavailable"]):
            raise TransientError(str(e))
        raise


def build_embedding_input(payload: Dict[str, Any]) -> str:
    """Match the input composition used in embed_summaries.py.
    Concatenate title, category, tagline, author, and description (fallback to content).
    """
    title = payload.get("title")
    category = payload.get("category")
    tagline = payload.get("tagline")
    author = payload.get("author")
    # Prefer 'description' for embedding; handle misspelling 'decription', fallback to 'content'.
    description = payload.get("description") or payload.get("decription")
    if description is None:
        description = payload.get("content")
    return safe_join_text([title, category, tagline, author, description])


def process_file(
    gclient: genai.Client,
    path: str,
    outdir: str,
    force: bool = False,
) -> Optional[Tuple[str, bool]]:
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        print(f"Failed to read {path}: {e}", file=sys.stderr)
        return None

    # Skip if embedding already present unless forced
    if not force and isinstance(data, dict) and "embedding" in data:
        # Return (path, updated=False) to indicate a skip
        return (path, False)

    text = build_embedding_input(data)
    try:
        vector = embed_text(gclient, text)
    except Exception as e:
        print(f"Failed to embed {path}: {e}", file=sys.stderr)
        return None

    data["embedding"] = {
        "model": "gemini-embedding-001",
        "dim": 1536,
        "vector": vector,
    }

    # Write to output directory using same filename, avoiding overwrite of input
    out_path = os.path.join(outdir, os.path.basename(path))
    try:
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    except Exception as e:
        print(f"Failed to write {out_path}: {e}", file=sys.stderr)
        return None

    # Return (path, updated=True) to indicate we wrote embedding
    return (out_path, True)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Read JSON files from an input directory, "
            "generate Gemini embeddings using the same logic as embed_summaries.py, "
            "and write the updated JSONs with an 'embedding' field into an output directory (no overwrite)."
        )
    )
    parser.add_argument("--indir", default="embeddings_copy", help="Input directory containing JSON files")
    parser.add_argument("--one", dest="one_id", default=None, help="Process only a single file id (without .json)")
    parser.add_argument("--force", action="store_true", help="Overwrite existing 'embedding' field if present")
    parser.add_argument("--outdir", default=None, help="Output directory to save JSON files with embeddings")

    args = parser.parse_args(argv)

    load_env()
    gclient = get_gemini_client()

    # Prompt interactively for input and output directories.
    # Provide sensible defaults based on repo layout.
    default_in = args.indir or "embeddings"
    default_out = args.outdir or "embeddings_content_desc"
    indir = prompt_for_directory("input folder containing JSON files", default_in)
    outdir = prompt_for_directory("output folder to save processed JSON files", default_out)

    if not indir:
        print("No input directory provided.", file=sys.stderr)
        return 1
    if not os.path.isdir(indir):
        print(f"Input directory not found: {indir}", file=sys.stderr)
        return 1
    if not outdir:
        print("No output directory provided.", file=sys.stderr)
        return 1
    os.makedirs(outdir, exist_ok=True)

    targets: List[str] = []
    if args.one_id:
        one_path = os.path.join(indir, f"{args.one_id}.json")
        if not os.path.exists(one_path):
            print(f"File not found: {one_path}", file=sys.stderr)
            return 1
        targets = [one_path]
    else:
        for name in os.listdir(indir):
            if name.endswith(".json"):
                targets.append(os.path.join(indir, name))

    if not targets:
        print("No JSON files found to process.")
        return 0

    processed = 0
    skipped = 0
    failures = 0

    for p in targets:
        res = process_file(gclient, p, outdir, force=args.force)
        if res is None:
            failures += 1
            continue
        path, updated = res
        if updated:
            processed += 1
            print(f"Wrote {path}")
        else:
            skipped += 1
            print(f"Skipped (embedding exists): {p}")

    print(f"Done. processed={processed} skipped={skipped} failures={failures}")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())