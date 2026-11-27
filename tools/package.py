"""Builds the pack you install and a dev kit (source, docs and tools).
Usage: python3 package.py <output folder>"""
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {"__pycache__", ".git"}
VERSION = "v2"


def add_tree(z, folder, arc_prefix):
    for dirpath, dirnames, filenames in os.walk(os.path.join(ROOT, folder)):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            z.write(full, os.path.join(arc_prefix, os.path.relpath(full, ROOT)))


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else ROOT
    os.makedirs(out, exist_ok=True)

    pack = os.path.join(out, f"Coolant-{VERSION}.zip")
    with zipfile.ZipFile(pack, "w", zipfile.ZIP_DEFLATED) as z:
        add_tree(z, "shaders", "")
        z.write(os.path.join(ROOT, "README.txt"), "README.txt")
    with zipfile.ZipFile(pack) as z:
        names = z.namelist()
        assert "shaders/shaders.properties" in names, "shaders/ must be at the root of the zip"
        print(f"{pack}: {len(names)} files")

    dev = os.path.join(out, f"Coolant-{VERSION}-dev.zip")
    with zipfile.ZipFile(dev, "w", zipfile.ZIP_DEFLATED) as z:
        for folder in ("shaders", "tools", "previews"):
            if os.path.isdir(os.path.join(ROOT, folder)):
                add_tree(z, folder, "")
        for name in ("README.txt", "DESIGN.md"):
            z.write(os.path.join(ROOT, name), name)
    with zipfile.ZipFile(dev) as z:
        print(f"{dev}: {len(z.namelist())} files")


if __name__ == "__main__":
    main()
