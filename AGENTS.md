# Coolant: instructions for AI coding agents

Coolant is an Iris shader pack (OptiFine format, GLSL 1.20 with legacy built-ins) for Minecraft
Java 1.21.11 on Fabric + Sodium + Iris. Its purpose is to look good without heating a laptop with a
weak integrated GPU (AMD Radeon 820M). Read CONTRIBUTING.md and DESIGN.md before changing anything.

## Setup

Run `bash tools/setup.sh` once (Ubuntu or Debian). It installs glslangValidator, Mesa (software
OpenGL) and the Python packages the tools need, and fetches the release tags that
`compare_profiles.py` compares against.

## Hard rules

- Cool and Coolest must not get more expensive. After every change, from `tools/`,
  `python3 compare_profiles.py v2` (or the latest release tag) must report `different: 0`, unless the
  task explicitly says to change them.
- `python3 validate.py` (0 errors, 0 problems) and `python3 core_check.py` (0 errors) must pass.
- Never edit the generated `.vsh`/`.fsh` wrappers. Edit `shaders/program/*.glsl` or `shaders/lib/*.glsl`,
  and change wrappers through the PROGRAMS table in `tools/gen_wrappers.py`.
- Every menu option needs a heat rating in `shaders/lang/en_US.lang` (CONTRIBUTING.md, section 6).
- Check Iris behavior in Iris' source before relying on it (github.com/IrisShaders/Iris, branch
  `1.21.11`), and add what you verified to DESIGN.md.
- Nobody can run Minecraft in a sandbox. In every pull request, list what you verified (command
  output, preview renders) and what still needs an in-game test. Don't claim anything works in-game.
- Keep changes small and focused, one topic per pull request, and update DESIGN.md (and README.txt
  if players will notice) in the same pull request.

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

## Code Review Rules

- Flag any change that makes `compare_profiles.py` report differences for Cool or Coolest without a
  stated reason.
- Flag new or renamed menu options without a heat rating label and tooltip in `shaders/lang/en_US.lang`.
- Flag hand edits to generated `.vsh`/`.fsh` wrappers.
- Flag new expensive work (extra passes, render targets, texture reads per pixel) that isn't behind
  an option that's off in Cool and Coolest.
- Flag claims that something works in Minecraft when only the sandbox tools were run.
