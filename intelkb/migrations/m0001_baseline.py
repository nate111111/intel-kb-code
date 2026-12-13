"""Format 1, the baseline (docs/DATA_FORMAT.md describes it file by file).

Repos created before format versioning have no format.yaml (format 0). Their files already have
the format-1 layout, so this step changes nothing but the stamp, which the runner writes.
"""
TO = 1
SUMMARY = "baseline: stamp format.yaml on a repo created before format versioning (no file changes)"


def apply(kb, dry_run: bool) -> dict:
    return {"changed": [], "notes": ["no content changes; format.yaml is written by the runner"]}


def apply_local(kb, dry_run: bool) -> dict:
    return {"changed": [], "notes": []}
