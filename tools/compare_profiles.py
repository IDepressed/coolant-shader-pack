"""Prove Cool and Coolest didn't change: preprocess every program (with Iris' macros and the
profile's options) in a baseline version of the pack and in the current pack, and compare.
Programs a profile switches off in shaders.properties (program.<name>.enabled) are skipped.
Usage: python3 compare_profiles.py <git tag, e.g. v2 | path to a baseline shaders folder> [new shaders folder]"""
import os, re, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
if len(sys.argv) < 2:
    sys.exit(__doc__)
OLD = sys.argv[1]
if not os.path.isdir(OLD):
    # A git ref: extract that version's shaders folder into a temporary directory
    tmp = tempfile.mkdtemp(prefix="coolant_baseline_")
    archive = subprocess.run(["git", "-C", REPO, "archive", OLD, "shaders"], capture_output=True)
    if archive.returncode != 0:
        sys.exit(f"{OLD} is neither a folder nor a git tag/commit: {archive.stderr.decode().strip()}")
    subprocess.run(["tar", "-x", "-C", tmp], input=archive.stdout, check=True)
    OLD = os.path.join(tmp, "shaders")
NEW = sys.argv[2] if len(sys.argv) > 2 else os.path.join(REPO, "shaders")


def toggles(root):
    """program.<name>.enabled=<OPTION> lines -> {name: option}"""
    path = os.path.join(root, "shaders.properties")
    text = open(path, encoding="latin-1").read() if os.path.exists(path) else ""
    return dict(re.findall(r"^program\.([\w/\-]+)\.enabled=(\w+)\s*$", text, re.M))


def default_on(root):
    text = open(os.path.join(root, "lib", "settings.glsl")).read()
    return set(re.findall(r"^#define (\w+)\s*(?://.*)?$", text, re.M))
MACROS = "#define IS_IRIS\n#define MC_VERSION 12111\n" + "".join(
    f"#define MC_RENDER_STAGE_{n} {i}\n" for i, n in enumerate(["NONE","SKY","SUNSET","CUSTOM_SKY","SUN","MOON","STARS","VOID"]))
def expand(root, path):
    out = []
    for line in open(path):
        m = re.match(r'\s*#include\s+"(/[^"]+)"', line)
        out.append(expand(root, os.path.join(root, m.group(1).lstrip("/"))) if m else line.rstrip("\n"))
    return "\n".join(out)
def pre(root, path, off):
    src = expand(root, path); lines = src.split("\n"); body = "\n".join(lines[1:])
    for o in off: body = re.sub(rf"^#define {o}\b", f"//#define {o}", body, flags=re.M)
    ext = ".vert" if path.endswith(".vsh") else ".frag"
    with tempfile.NamedTemporaryFile("w", suffix=ext, delete=False) as tf:
        tf.write(lines[0] + "\n" + MACROS + body + "\n"); name = tf.name
    r = subprocess.run(["glslangValidator", "-E", name], capture_output=True, text=True); os.unlink(name)
    toks = re.sub(r"\s+", " ", r.stdout).strip()
    return toks
profiles = {"COOL": [], "COOLEST": ["CLOUDS","BLOOM","WATER_WAVES","WATER_CLOUD_REFLECTIONS","WAVING_PLANTS","WAVING_LEAVES"]}
same = diff = skipped = 0
switches = {**toggles(OLD), **toggles(NEW)}
for pn, off in profiles.items():
    on_old = default_on(OLD) - set(off); on_new = default_on(NEW) - set(off)
    for folder in ["", "world-1", "world1"]:
        od = os.path.join(OLD, folder); nd = os.path.join(NEW, folder)
        old_files = sorted(f for f in os.listdir(od) if f.endswith((".vsh", ".fsh")))
        new_files = sorted(f for f in os.listdir(nd) if f.endswith((".vsh", ".fsh")))
        for f in old_files:
            prog = (folder + "/" if folder else "") + f[:-4]
            opt = switches.get(prog)
            if opt and opt not in on_old and opt not in on_new:
                skipped += 1      # this profile doesn't run the program at all
                continue
            if not os.path.exists(os.path.join(nd, f)):
                print(f"MISSING {pn} {folder or 'root'} {f}: in the baseline but not in the new pack")
                diff += 1
                continue
            a = pre(OLD, os.path.join(od, f), off); b = pre(NEW, os.path.join(nd, f), off)
            if a == b: same += 1
            else:
                diff += 1
                # show first difference
                i = next(k for k in range(min(len(a), len(b))) if a[k] != b[k]) if a[:min(len(a),len(b))] != b[:min(len(a),len(b))] else min(len(a), len(b))
                print(f"DIFF {pn} {folder or 'root'} {f}: ...{a[max(0,i-80):i+80]}...\n   vs ...{b[max(0,i-80):i+80]}...")
        extra = sorted(f for f in set(new_files) - set(old_files)
                       if not (switches.get((folder + "/" if folder else "") + f[:-4]) not in (None, *on_new)))
        if extra:
            print(f"NEW {pn} {folder or 'root'}: program files that this profile would run: {extra}")
            diff += len(extra)
print(f"identical: {same}, different: {diff}, skipped (switched off in this profile): {skipped}")
sys.exit(1 if diff else 0)
