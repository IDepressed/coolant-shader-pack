# Coolant: notes for AI coding agents

Coolant is an Iris shader pack (OptiFine format, GLSL 1.20 with legacy built-ins) for Minecraft
Java 1.21.11 on Fabric + Sodium + Iris. Its purpose is to look good without heating a laptop with a
weak integrated GPU (Radeon 820M). Read CONTRIBUTING.md and DESIGN.md before changing anything.

## Hard rules

- Cool and Coolest must not get more expensive. After every change, from `tools/`:
  `python3 compare_profiles.py v2` (or the latest release tag) must report `different: 0`, unless the
  task is explicitly to change them.
- `python3 validate.py` (0 errors, 0 problems) and `python3 core_check.py` (0 errors) must pass.
- Never edit the generated `.vsh`/`.fsh` wrappers. Edit `shaders/program/*.glsl` or `shaders/lib/*.glsl`,
  and change wrappers through the PROGRAMS table in `tools/gen_wrappers.py`.
- Every menu option needs a heat rating in `shaders/lang/en_US.lang` (CONTRIBUTING.md, section 6).
- Check Iris behavior in Iris' source before relying on it (github.com/IrisShaders/Iris, branch
  `1.21.11`), and add what you verified to DESIGN.md.
- You can't run Minecraft. Say plainly what you verified (compiles, comparisons, preview renders)
  and what still needs an in-game test. Don't claim something works in-game.

## Commands (run from tools/)

```
python3 gen_wrappers.py                                  # regenerate wrappers
python3 validate.py                                      # compile all profiles and dimensions + menu checks
python3 core_check.py                                    # Iris core-profile conversion emulation
python3 compare_profiles.py v2                           # prove Cool/Coolest unchanged
python3 preview.py out.png noon COOL                     # render the test scene
python3 compare_sheet.py out.png shadows,water_reflect COOL,WARM
python3 package.py ../dist                               # build release zips
```

Setup: `sudo apt-get install -y glslang-tools libegl-mesa0 libgl1-mesa-dri` and
`pip install PyOpenGL numpy pillow`.
