"""Create the original workspace folder names used by the scripts and run records.

The study was run in a workspace with Turkish folder names. This repository uses English
folder names; the scripts and records still refer to the original ones. This helper creates
each original name as a link to its English folder (a symbolic link, or a directory junction
on Windows when symbolic links are not permitted). No file is copied or changed.

Usage (from the repository root):  python tools/restore_layout.py
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# original name -> English folder in this repository
LAYOUT = {
    "araclar": "tools",
    "hipotezler": "preregistration",
    "varyantlar": "policies",
    "kuyruk": "queues",
    "sonuclar": "results",
    "rakip": "baseline",
}


def link(original: Path, target: Path) -> str:
    try:
        os.symlink(target.name, original, target_is_directory=True)
        return "symlink"
    except (OSError, NotImplementedError):
        if os.name == "nt":
            r = subprocess.run(["cmd", "/c", "mklink", "/J", str(original), str(target)],
                               capture_output=True)
            if r.returncode == 0:
                return "junction"
        raise


def main() -> int:
    ok = True
    for original, english in LAYOUT.items():
        src, dst = ROOT / original, ROOT / english
        if not dst.is_dir():
            print(f"missing folder: {english}/")
            ok = False
            continue
        if src.exists() or src.is_symlink():
            print(f"{original}/ already exists, skipped")
            continue
        try:
            kind = link(src, dst)
            print(f"{original}/ -> {english}/ ({kind})")
        except OSError as e:
            print(f"could not create {original}/: {e}")
            ok = False
    print("done" if ok else "finished with errors")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
