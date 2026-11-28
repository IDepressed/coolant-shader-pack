"""Validate the Coolant pack:
 1. expand #includes the way Iris does (paths relative to shaders/)
 2. for each profile x dimension x program x stage, compile with glslangValidator
 3. compile + link each vertex/fragment pair with Mesa's real GLSL compiler
 4. sanity-check the settings menu, profiles, sliders and language file
"""
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "shaders"))
DIMS = {"": "OVERWORLD", "world-1": "NETHER", "world1": "END"}

# Macros Iris injects that the pack relies on
IRIS_MACROS = """#define IS_IRIS
#define MC_VERSION 12111
#define MC_RENDER_STAGE_NONE 0
#define MC_RENDER_STAGE_SKY 1
#define MC_RENDER_STAGE_SUNSET 2
#define MC_RENDER_STAGE_CUSTOM_SKY 3
#define MC_RENDER_STAGE_SUN 4
#define MC_RENDER_STAGE_MOON 5
#define MC_RENDER_STAGE_STARS 6
#define MC_RENDER_STAGE_VOID 7
"""

COOLEST_OFF = ["CLOUDS", "BLOOM", "WATER_WAVES", "WATER_CLOUD_REFLECTIONS", "WAVING_PLANTS", "WAVING_LEAVES"]
# Every boolean that is on by default (catches code that only compiles with options on)
ALL_BOOLS = COOLEST_OFF + ["HAND_LIGHT", "VIGNETTE"]
WARM_ON = ["SHADOWS", "WATER_SSR"]
WARM_DEFAULTS = WARM_ON + ["WARM_LOOK"]

# Profiles as the menu defines them, plus stress variants
PROFILES = {
    "COOL": {},
    "COOLEST": {"off": COOLEST_OFF},
    "ALL_OFF": {"off": ALL_BOOLS},
    "WARM": {"on": WARM_DEFAULTS},
    "WARM_CLEAN_REFLECTIONS": {"on": WARM_DEFAULTS + ["SSR_CLEANUP"]},
    "WARM_ALL": {"on": WARM_DEFAULTS + ["SSR_CLEANUP", "SHADOW_ENTITIES"], "values": {"SHADOW_MAX_HEIGHT": "0"}},
    "WARM_MIN": {"on": WARM_ON, "off": ALL_BOOLS},
}


def expand(path, seen_stack=(), root=None):
    root = root or ROOT
    out = []
    with open(path) as fh:
        for line in fh:
            m = re.match(r'\s*#include\s+"(/[^"]+)"', line)
            if m:
                inc = os.path.join(root, m.group(1).lstrip("/"))
                if inc in seen_stack:
                    raise RuntimeError(f"include cycle: {inc}")
                out.append(expand(inc, seen_stack + (inc,), root))
            else:
                out.append(line.rstrip("\n"))
    return "\n".join(out)


def as_profile(profile):
    """Accepts a profile dict, a profile name, or a plain list of options to turn off (old style)."""
    if profile is None:
        return {}
    if isinstance(profile, str):
        return PROFILES[profile]
    if isinstance(profile, (list, tuple)):
        return {"off": list(profile)}
    return profile


def enabled_options(profile):
    """Boolean options that are on for this profile (defaults from settings.glsl, then the profile)."""
    p = as_profile(profile)
    settings = open(os.path.join(ROOT, "lib/settings.glsl")).read()
    on = set(re.findall(r"^#define (\w+)\s*(?://.*)?$", settings, re.M))
    on |= set(p.get("on", []))
    on -= set(p.get("off", []))
    return on


def build_source(prog_path, profile=None, root=None):
    p = as_profile(profile)
    src = expand(prog_path, root=root)
    lines = src.split("\n")
    assert lines[0].startswith("#version"), prog_path
    body = "\n".join(lines[1:])
    for opt in p.get("on", []):
        body = re.sub(rf"^//#define {opt}\b", f"#define {opt}", body, flags=re.M)
    for opt in p.get("off", []):
        body = re.sub(rf"^#define {opt}\b", f"//#define {opt}", body, flags=re.M)
    for opt, val in p.get("values", {}).items():
        body = re.sub(rf"^#define {opt} \S+", f"#define {opt} {val}", body, flags=re.M)
    return lines[0] + "\n" + IRIS_MACROS + body + "\n"


def programs_in(folder_path):
    return sorted({f[:-4] for f in os.listdir(folder_path) if f.endswith(".fsh")})


def glslang_check(src, stage):
    ext = {"vsh": "vert", "fsh": "frag"}[stage]
    with tempfile.NamedTemporaryFile("w", suffix="." + ext, delete=False) as tf:
        tf.write(src)
        name = tf.name
    r = subprocess.run(["glslangValidator", name], capture_output=True, text=True)
    os.unlink(name)
    out = (r.stdout + r.stderr).strip()
    lines = [l for l in out.splitlines() if l.strip() and not l.strip().endswith(name)]
    return r.returncode == 0, "\n".join(lines)


def main(profile_names=None):
    sys.path.insert(0, os.path.dirname(__file__))
    import glctx
    from OpenGL import GL
    glctx.make_context()

    errors = 0
    warnings = []
    checked = 0
    for pname in profile_names or PROFILES:
        prof = PROFILES[pname]
        for folder, dim in DIMS.items():
            d = os.path.join(ROOT, folder) if folder else ROOT
            for prog in programs_in(d):
                srcs = {}
                for stage in ("vsh", "fsh"):
                    path = os.path.join(d, f"{prog}.{stage}")
                    if not os.path.exists(path):
                        errors += 1
                        print(f"[missing] {folder or 'root'}/{prog}.{stage}")
                        continue
                    srcs[stage] = build_source(path, prof)
                    ok, msg = glslang_check(srcs[stage], stage)
                    checked += 1
                    if not ok:
                        errors += 1
                        print(f"[glslang FAIL] {pname} {dim} {prog}.{stage}\n{msg}\n")
                    elif msg:
                        warnings.append(f"[glslang note] {pname} {dim} {prog}.{stage}: {msg}")
                if len(srcs) < 2:
                    continue
                prog_id = GL.glCreateProgram()
                shaders = []
                for stage, gltype in (("vsh", GL.GL_VERTEX_SHADER), ("fsh", GL.GL_FRAGMENT_SHADER)):
                    sh = GL.glCreateShader(gltype)
                    GL.glShaderSource(sh, srcs[stage])
                    GL.glCompileShader(sh)
                    log = GL.glGetShaderInfoLog(sh)
                    log = log.decode() if isinstance(log, bytes) else log
                    if not GL.glGetShaderiv(sh, GL.GL_COMPILE_STATUS):
                        errors += 1
                        print(f"[mesa FAIL] {pname} {dim} {prog}.{stage}\n{log}\n")
                    elif log.strip():
                        warnings.append(f"[mesa note] {pname} {dim} {prog}.{stage}: {log.strip()}")
                    GL.glAttachShader(prog_id, sh)
                    shaders.append(sh)
                GL.glLinkProgram(prog_id)
                if not GL.glGetProgramiv(prog_id, GL.GL_LINK_STATUS):
                    log = GL.glGetProgramInfoLog(prog_id)
                    log = log.decode() if isinstance(log, bytes) else log
                    errors += 1
                    print(f"[mesa LINK FAIL] {pname} {dim} {prog}\n{log}\n")
                for sh in shaders:
                    GL.glDeleteShader(sh)
                GL.glDeleteProgram(prog_id)
    print(f"compiled {checked} shader stages (x2 compilers), errors: {errors}")
    uniq = sorted(set(w.split(': ', 1)[1] if ': ' in w else w for w in warnings))
    if uniq:
        print(f"{len(warnings)} compiler notes; unique messages:")
        for w in uniq[:20]:
            print("   ", w[:300])
    errors += check_menu()
    return errors


def check_menu():
    """Cross-check options, shaders.properties and the language file, using Iris' rules."""
    errs = 0
    settings = open(os.path.join(ROOT, "lib/settings.glsl")).read()
    bools = set(re.findall(r"^(?://)?#define (\w+)\s*(?://.*)?$", settings, re.M))
    values = {}
    for name, val, opts in re.findall(r"^#define (\w+) ([\d.]+) // \[([^\]]+)\]", settings, re.M):
        values[name] = (val, opts.split())
    # const options (Iris only allows a fixed list of names, e.g. shadowDistance)
    for dp, _, fs in os.walk(os.path.join(ROOT, "lib")):
        for f in fs:
            text = open(os.path.join(dp, f)).read()
            for name, val, opts in re.findall(
                    r"^const (?:int|float|bool) (\w+) = ([\w.]+); // \[([^\]]+)\]", text, re.M):
                values[name] = (val, opts.split())
    for name, (val, opts) in values.items():
        if val not in opts:
            print(f"[menu] default {val} of {name} not in its value list {opts}")
            errs += 1
    all_opts = bools | set(values)
    props = open(os.path.join(ROOT, "shaders.properties")).read()
    lang = open(os.path.join(ROOT, "lang/en_US.lang"), encoding="utf-8").read()
    profiles = set(re.findall(r"^profile\.(\w+)=", props, re.M))
    listed = set()
    screens = set(re.findall(r"^screen\.(\w+)=", props, re.M)) - {"columns"}
    for key, val in re.findall(r"^screen(?:\.(\w+))?\.columns=(.*)$", props, re.M):
        if key and key not in screens:
            print(f"[menu] screen.{key}.columns refers to a screen that doesn't exist")
            errs += 1
        if not val.strip().isdigit():
            print(f"[menu] column count for screen {key or '(main)'} isn't a number: {val}")
            errs += 1
    for key, val in re.findall(r"^(screen(?:\.\w+)?|sliders|profile\.\w+)=(.*)$", props, re.M):
        if key == "screen.columns":
            continue
        for tok in val.split():
            if tok.startswith("[") or tok.startswith("<"):
                continue
            if tok.startswith("profile."):
                if tok[len("profile."):] not in profiles:
                    print(f"[menu] {key} references unknown profile {tok}")
                    errs += 1
                continue
            name = tok.lstrip("!").split(":")[0]
            if key.startswith("profile.") and name.startswith("program."):
                continue
            listed.add(name)
            if name not in all_opts:
                print(f"[menu] {key} references unknown option {name}")
                errs += 1
    for o in sorted(all_opts - listed):
        print(f"[menu] option {o} is not shown in any screen")
        errs += 1
    for o in sorted(all_opts):
        if f"option.{o}=" not in lang:
            print(f"[menu] no label for {o} in en_US.lang")
            errs += 1
    # value labels must name a real option and one of its allowed values
    for name, v in re.findall(r"^value\.(\w+)\.([\w.]+)=", lang, re.M):
        if name not in values:
            print(f"[menu] value label for {name}, which isn't a slider/list option")
            errs += 1
        elif v not in values[name][1]:
            print(f"[menu] value label {name}.{v} isn't one of the allowed values {values[name][1]}")
            errs += 1
    for p in sorted(profiles):
        if f"profile.{p}=" not in lang:
            print(f"[menu] no label for profile {p}")
            errs += 1
    # Iris only recognizes a boolean option if some shader file checks it with #ifdef/#ifndef
    code = ""
    for dp, _, fs in os.walk(ROOT):
        for f in fs:
            if f.endswith((".glsl", ".vsh", ".fsh")):
                code += open(os.path.join(dp, f)).read()
    for b in sorted(bools):
        if not re.search(rf"^\s*#ifn?def {b}\b", code, re.M):
            print(f"[menu] boolean {b} is never checked with #ifdef/#ifndef, so Iris won't list it")
            errs += 1
    # program toggles must name programs that exist
    for prog, expr in re.findall(r"^program\.([\w/\-]+)\.enabled=(.*)$", props, re.M):
        if not os.path.exists(os.path.join(ROOT, prog + ".fsh")):
            print(f"[menu] program.{prog}.enabled refers to a program that doesn't exist")
            errs += 1
        for name in re.findall(r"\w+", expr):
            if name not in bools:
                print(f"[menu] program.{prog}.enabled uses unknown option {name}")
                errs += 1
    print(f"menu check: {len(bools)} toggles, {len(values)} sliders/values, "
          f"{len(profiles)} profiles, problems: {errs}")
    return errs


if __name__ == "__main__":
    names = sys.argv[1:] or None
    sys.exit(1 if main(names) else 0)
