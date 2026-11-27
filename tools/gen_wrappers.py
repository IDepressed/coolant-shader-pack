"""Generate the small per-dimension program files (.vsh/.fsh) that Iris loads.
Each one just sets a few #defines and includes the real program from shaders/program/."""
import os
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "shaders"))

# program name -> (source file in program/, extra defines)
PROGRAMS = {
    "gbuffers_basic":            ("gbuffers_basic.glsl", ["NO_SHADOW_LOOKUP"]),
    "gbuffers_textured":         ("gbuffers_lit.glsl", ["PROGRAM_PARTICLES"]),
    "gbuffers_textured_lit":     ("gbuffers_lit.glsl", ["PROGRAM_PARTICLES"]),
    "gbuffers_skybasic":         ("gbuffers_skybasic.glsl", []),
    "gbuffers_skytextured":      ("gbuffers_skytextured.glsl", []),
    "gbuffers_clouds":           ("gbuffers_lit.glsl", ["PROGRAM_CLOUDS"]),
    "gbuffers_terrain":          ("gbuffers_lit.glsl", ["PROGRAM_TERRAIN"]),
    "gbuffers_damagedblock":     ("gbuffers_damagedblock.glsl", []),
    "gbuffers_block":            ("gbuffers_lit.glsl", ["PROGRAM_BLOCK"]),
    "gbuffers_beaconbeam":       ("gbuffers_emissive.glsl", ["PROGRAM_BEACON"]),
    "gbuffers_entities":         ("gbuffers_lit.glsl", ["PROGRAM_ENTITIES"]),
    "gbuffers_entities_glowing": ("gbuffers_lit.glsl", ["PROGRAM_ENTITIES"]),
    "gbuffers_armor_glint":      ("gbuffers_emissive.glsl", ["PROGRAM_GLINT"]),
    "gbuffers_spidereyes":       ("gbuffers_emissive.glsl", ["PROGRAM_SPIDEREYES"]),
    "gbuffers_lightning":        ("gbuffers_emissive.glsl", ["PROGRAM_LIGHTNING"]),
    "gbuffers_hand":             ("gbuffers_lit.glsl", ["PROGRAM_HAND"]),
    "gbuffers_hand_water":       ("gbuffers_lit.glsl", ["PROGRAM_HAND"]),
    "gbuffers_weather":          ("gbuffers_lit.glsl", ["PROGRAM_WEATHER", "NO_SHADOW_LOOKUP"]),
    "gbuffers_water":            ("gbuffers_water.glsl", []),
    "deferred":                  ("deferred.glsl", []),
    "final":                     ("final.glsl", []),
    # Warm profile only (turned on and off from shaders.properties)
    "shadow":                    ("shadow.glsl", ["SHADOW_PASS"], ["OVERWORLD"]),
    "composite":                 ("composite.glsl", [], ["OVERWORLD", "END"]),   # no water in the Nether
}

DIMENSIONS = {
    "": "OVERWORLD",       # shaders/ itself: Overworld (and any modded dimension)
    "world-1": "NETHER",
    "world1": "END",
}

STAGES = {"vsh": "VERTEX_SHADER", "fsh": "FRAGMENT_SHADER"}


def main():
    count = 0
    for folder, dim in DIMENSIONS.items():
        out_dir = os.path.join(ROOT, folder) if folder else ROOT
        os.makedirs(out_dir, exist_ok=True)
        for name, spec in PROGRAMS.items():
            src, defines = spec[0], spec[1]
            dims = spec[2] if len(spec) > 2 else list(DIMENSIONS.values())
            if dim not in dims:
                stale = [os.path.join(out_dir, f"{name}.{e}") for e in STAGES]
                for path in stale:
                    if os.path.exists(path):
                        os.remove(path)
                continue
            for ext, stage in STAGES.items():
                lines = ["#version 120", f"#define {stage}", f"#define {dim}"]
                lines += [f"#define {d}" for d in defines]
                lines.append(f'#include "/program/{src}"')
                with open(os.path.join(out_dir, f"{name}.{ext}"), "w", newline="\n") as fh:
                    fh.write("\n".join(lines) + "\n")
                count += 1
    print(f"wrote {count} program files")


if __name__ == "__main__":
    main()
