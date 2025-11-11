import os
import csv
import argparse


def load_mapping(csv_path):
    """Load mapping from 'linear_identifier' -> 'source_id' from the CSV."""
    mapping = {}
    with open(csv_path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        if 'linear_identifier' not in reader.fieldnames or 'source_id' not in reader.fieldnames:
            raise ValueError(
                f"CSV must contain 'linear_identifier' and 'source_id' columns. Found: {reader.fieldnames}"
            )
        for row in reader:
            key = (row.get('linear_identifier') or '').strip()
            val = (row.get('source_id') or '').strip()
            if key:
                # Prefer last non-empty source_id if duplicates appear
                if val:
                    mapping[key] = val
    return mapping


def plan_renames(bytes_dir, mapping, extension_filter='.txt'):
    """Create a list of planned renames (src_path, dst_path)."""
    plans = []
    missing = []
    for name in os.listdir(bytes_dir):
        src_path = os.path.join(bytes_dir, name)
        if not os.path.isfile(src_path):
            continue
        if extension_filter and not name.endswith(extension_filter):
            continue
        base = name[: -len(extension_filter)] if extension_filter else os.path.splitext(name)[0]
        target = mapping.get(base)
        if not target:
            missing.append(base)
            continue
        # Sanitize target filename
        safe_target = target.replace('/', '_').replace(' ', '_')
        dst_name = f"{safe_target}{extension_filter or ''}"
        dst_path = os.path.join(bytes_dir, dst_name)
        if src_path == dst_path:
            # Already named correctly
            continue
        plans.append((src_path, dst_path))
    return plans, missing


def apply_renames(plans):
    """Execute renames safely (skip if destination exists)."""
    completed = 0
    skipped_exists = 0
    for src, dst in plans:
        if os.path.exists(dst):
            skipped_exists += 1
            print(f"[Skip] Destination exists: {dst}")
            continue
        try:
            os.rename(src, dst)
            completed += 1
            print(f"[Renamed] {os.path.basename(src)} -> {os.path.basename(dst)}")
        except Exception as e:
            print(f"[Error] Failed to rename {src} -> {dst}: {e}")
    return completed, skipped_exists


def main():
    parser = argparse.ArgumentParser(description="Rename bytes text files using CSV mapping from linear_identifier to source_id.")
    parser.add_argument(
        "--bytes-dir",
        default="database/content/bytes",
        help="Directory containing .txt files to rename",
    )
    parser.add_argument(
        "--csv-path",
        default="database/content/bytes_rows.csv",
        help="CSV file with columns 'linear_identifier' and 'source_id'",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Only print planned renames without applying",
    )
    args = parser.parse_args()

    bytes_dir = os.path.expanduser(os.path.expandvars(args.bytes_dir))
    csv_path = os.path.expanduser(os.path.expandvars(args.csv_path))

    if not os.path.isdir(bytes_dir):
        print(f"[Error] Bytes directory not found: {bytes_dir}")
        return 1
    if not os.path.isfile(csv_path):
        print(f"[Error] CSV file not found: {csv_path}")
        return 1

    print(f"Bytes dir: {bytes_dir}")
    print(f"CSV path: {csv_path}")

    try:
        mapping = load_mapping(csv_path)
    except Exception as e:
        print(f"[Error] Failed to load mapping: {e}")
        return 1

    plans, missing = plan_renames(bytes_dir, mapping, extension_filter='.txt')

    print(f"\nPlanned renames: {len(plans)}; missing matches: {len(missing)}")
    for src, dst in plans[:50]:
        print(f"  {os.path.basename(src)} -> {os.path.basename(dst)}")
    if len(plans) > 50:
        print("  ... (truncated)")

    if missing:
        print("\nNo CSV match for these base names (first 50 shown):")
        for m in missing[:50]:
            print(f"  {m}")
        if len(missing) > 50:
            print("  ... (truncated)")

    if args.dry_run:
        print("\nDry-run complete. No files were renamed.")
        return 0

    completed, skipped_exists = apply_renames(plans)
    print("\n--- Summary ---")
    print(f"Renamed: {completed}")
    print(f"Skipped (destination exists): {skipped_exists}")
    print(f"No match in CSV: {len(missing)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())