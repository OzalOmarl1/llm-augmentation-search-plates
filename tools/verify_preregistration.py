"""Check every SHA-256 fingerprint file (*.sha256) in the repository.

Each fingerprint was written when its file (protocol, annex, hypothesis card, prompt template,
policy or decision record) was sealed, before the runs it governs. A mismatch means that the
file differs from the sealed version.

Usage (from the repository root):  python tools/verify_preregistration.py
"""
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP = {".git", ".venv", "__pycache__"}
ORIGINAL = {"araclar": "tools", "hipotezler": "preregistration", "varyantlar": "policies",
            "kuyruk": "queues", "sonuclar": "results", "rakip": "baseline"}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def resolve(fp: Path, name: str) -> Path:
    """Names are relative to the fingerprint file or, for a few records, to the workspace root
    with its original folder names, which map to the English folders of this repository."""
    local = fp.parent / name
    if local.is_file() or "/" not in name:
        return local
    first, _, rest = name.partition("/")
    return ROOT / ORIGINAL.get(first, first) / rest


def main() -> int:
    ok = bad = missing = 0
    for fp in sorted(ROOT.rglob("*.sha256")):
        if SKIP & set(fp.relative_to(ROOT).parts):
            continue
        for line in fp.read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if not parts:
                continue
            digest = parts[0].lower()
            name = parts[1].lstrip("*") if len(parts) > 1 else fp.name[: -len(".sha256")]
            target = resolve(fp, name)
            rel = target.relative_to(ROOT).as_posix()
            if not target.is_file():
                missing += 1
                print(f"MISSING   {rel}")
            elif sha256(target) == digest:
                ok += 1
                print(f"ok        {rel}  {digest[:8]}...{digest[-4:]}")
            else:
                bad += 1
                print(f"MISMATCH  {rel}")
    print(f"\n{ok} verified, {bad} mismatched, {missing} missing")
    return 0 if bad == 0 and missing == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
