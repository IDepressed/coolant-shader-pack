# Working on Coolant

Everything you need to pick this project up. Read it once before your first change.

## 1. What matters most

Coolant exists so a laptop with weak integrated graphics (target: AMD Radeon 820M, 2 compute units,
shared memory, 15 to 28 W shared with the CPU) can run a nice-looking shader pack without getting hot.
In order of priority:

1. **Cool and Coolest must never get more expensive.** Any change that touches what they run has
   to be a deliberate, documented decision. `tools/compare_profiles.py` proves whether they changed.
2. **Everything compiles, in every profile and dimension.** `tools/validate.py` checks this.
3. **Every setting carries an honest heat rating** in the menu (see section 6).
4. Looks come after all of that. Expensive effects go in Warm, or behind their own switch.

## 2. Read these first

1. [README.txt](README.txt): the pack from a player's point of view (settings, heat test, troubleshooting).
2. [DESIGN.md](DESIGN.md): how each pass works, the render targets, and the list of Iris behaviors
   the pack relies on, checked in Iris' source. It also lists what hasn't been seen working in-game yet.
3. [tools/README.md](tools/README.md): what each test tool does.

## 3. Setup

The tools need Python 3, glslangValidator and an OpenGL 4.5 driver. On Ubuntu or Debian (or WSL,
or a cloud sandbox), `bash tools/setup.sh` installs everything and fetches the release tags. By hand:

```
sudo apt-get install -y glslang-tools libegl-mesa0 libgl1-mesa-dri
pip install PyOpenGL numpy pillow        # add --break-system-packages if pip refuses
```

On Windows, see tools/README.md (use glfw instead of EGL; glslangValidator comes with the Vulkan SDK).

For in-game testing you need Minecraft Java 1.21.11 with Fabric, Sodium and Iris. Point Iris at your
working copy: put a folder link (or a copy) of this repository in `shaderpacks/`. Iris loads a folder
that contains `shaders/`. Press R in-game to reload after editing.

## 4. The workflow for every change

Run these from `tools/`:

1. Make the change in `shaders/lib/` or `shaders/program/`. The `.vsh`/`.fsh` files are generated
   wrappers, so don't edit them by hand.
2. If you added or removed a program, or changed its defines: `python3 gen_wrappers.py`
3. `python3 validate.py`: expect `errors: 0` and `problems: 0`.
4. `python3 core_check.py`: expect 0 errors.
5. `python3 compare_profiles.py v2` (or the latest release tag): expect `different: 0`. If Cool or
   Coolest changed on purpose, say why in the commit message and update DESIGN.md.
6. Look at the result: `python3 preview.py out.png noon COOL` (scenarios and profiles are listed in
   tools/README.md), or `python3 compare_sheet.py out.png shadows,water_reflect COOL,WARM`.
   The preview is a synthetic scene with no real Minecraft lighting data, so it can't replace an
   in-game check.
7. Update DESIGN.md (and README.txt if players will notice), then commit.

## 5. Rules for changes

- Don't trust an Iris behavior you haven't checked. Look it up in the Iris source (DESIGN.md notes
  the branch and commit used so far) and add it to the list in DESIGN.md.
- Iris only lists a boolean option if some shader file checks it with `#ifdef`/`#ifndef`, not
  `#if defined`. validate.py checks this.
- New expensive work goes behind an option that's off in Cool and Coolest, and both profiles list
  that option explicitly (`!OPTION`) in shaders.properties, so switching profiles resets it.
- Programs that only one profile needs get a `program.<name>.enabled=<OPTION>` line, so Iris doesn't
  run them at all otherwise.
- Keep the code readable: plain names, short comments that say why.

## 6. Adding a menu option

1. `shaders/lib/settings.glsl`: `#define NAME value // [allowed values]`, or `//#define NAME` for an
   off-by-default switch.
2. `shaders/shaders.properties`: add it to a `screen.<NAME>=` line, to `sliders=` if it's a slider,
   and to every profile (`NAME` / `!NAME`, or `NAME=value`).
3. `shaders/lang/en_US.lang`:
   - `option.NAME=Label  §7Heat: <rating>` where the rating is `§aBasically none`, `§eLow`,
     `§6Medium` or `§cHigh`.
   - `option.NAME.comment=` saying what it does, then `Heat: <rating>§r.` and why.
   - Switches always show plain On/Off, so their rating goes in the label. Sliders can also label
     each value with `value.NAME.<value>=`, using the value exactly as written in its list.
   - DESIGN.md ("Heat ratings in the menu") explains how the ratings are chosen. They're estimates
     from how much work an effect adds. If you measure real numbers, update them.
4. If it changes the cost of a profile, add it to that profile's options in `tools/validate.py`
   (PROFILES) and check the screen's "up to" rating in the lang file.
5. Run the workflow in section 4. validate.py catches missing labels, unknown options and bad
   value labels.

## 7. Adding a program

Add it to the PROGRAMS table in `tools/gen_wrappers.py`: source file, extra defines, and optionally
which dimensions get it (`["OVERWORLD", "END"]`). Dimension folders (`world-1/`, `world1/`) don't
fall back to the root programs in Iris, so a program that should run there needs its own wrapper.
Then run gen_wrappers.py and the workflow above.

## 8. Making a release

1. Run the whole workflow in section 4.
2. Set VERSION in `tools/package.py`, then `python3 package.py ../dist` (dist/ is ignored by git).
3. Unzip the pack zip somewhere else and check that `shaders/` is at its root.
4. Tag the release commit (`git tag v3`, `git push origin v3`). The next release compares against it.
5. On GitHub: Releases > Draft a new release > pick the tag > attach the pack zip > publish.

## 9. What's verified and what isn't

Verified: compiles in glslangValidator and Mesa for every profile and dimension (including an
emulation of Iris' conversion to core-profile GLSL); Cool and Coolest preprocess to the same code as
v1; the test scene renders correctly; the Iris behaviors listed in DESIGN.md were checked in the
source.

**Not verified: anything inside Minecraft.** DESIGN.md has the full list ("Not yet run inside
Minecraft"). For a first in-game test, on Cool:
- the sky, sun, clouds, water and torches look right in the day, at sunset and at night;
- leaves and grass have see-through gaps (Iris adds the alpha test), and glowing blocks glow;
- the Nether and the End load and look right.

Then on Warm:
- at noon, trees and walls cast shadows on the side away from the sun, and the shadows fade out
  smoothly around 40 blocks away instead of ending in a line;
- a platform more than 16 blocks up casts no shadow;
- water by a shore reflects the blocks behind it, and nothing else looks mirrored, including rain
  and your held item.

Note the Iris and Sodium versions you tested with.

## 10. Known trade-offs (on purpose)

- Cool and Coolest have no shadow map. Shade comes from Minecraft's sky light, so tall things don't
  cast long shadows.
- With the height limit on, giant jungle tree tops don't shade the ground under them. Falling back
  to sky-light shading for those was tried and reverted (DESIGN.md explains why).
- Block reflections only show what's on screen. Off-screen things fall back to the sky reflection.
- Warm's shadows stop at Shadow Distance, and start fading sooner when the sun is low.

## 11. Ideas for next steps

1. **Test in-game** with the checklist above, and fix what comes up. This matters most.
2. **Measure the heat ratings.** They're estimates. Logging GPU power and temperature (for example
   with HWiNFO or AMD Software) per setting at a fixed FPS cap would turn them into real numbers.
3. **Automatic checks on GitHub:** a GitHub Actions workflow that installs glslang and Mesa and runs
   validate.py, core_check.py and compare_profiles.py on every push. Not set up yet.
4. Cheaper Block Reflections: DESIGN.md lists two savings that haven't been done (a smaller
   colortex1, or doing the reflections in the final pass).
5. A live "total heat" readout would need a separate Fabric mod, because Iris' menu can only show
   fixed text.
6. Translations: copy `shaders/lang/en_US.lang` to another language file.

## 12. Working with AI coding agents

[AGENTS.md](AGENTS.md) gives AI coding agents the rules and commands above in short form, plus
review rules. OpenAI Codex reads AGENTS.md automatically, and Claude Code reads CLAUDE.md, which
imports it. When an agent works in a sandbox (for example a Codex environment), use
`bash tools/setup.sh` as the setup script. Agents can't run Minecraft either, so every pull request
should say what was checked and what still needs an in-game test, and someone has to try it
in-game before it's merged into a release.
