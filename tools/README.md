# Coolant test tools

Nothing here runs Minecraft. These tools catch shader compile errors and let you look at
the pack's output on a synthetic scene, using a software OpenGL driver.

## Setup (Linux, e.g. a Claude Code cloud sandbox)

```
sudo apt-get install -y glslang-tools libegl-mesa0 libgl1-mesa-dri
pip install PyOpenGL numpy pillow        # add --break-system-packages if pip refuses
```

`glctx.py` creates a headless OpenGL 4.5 compatibility context through EGL with Mesa's
llvmpipe driver.

**On Windows**, EGL/Mesa isn't available. Change `glctx.make_context()` to open a hidden window
with `glfw` (`pip install glfw`) and a compatibility-profile context instead. That compiles with
the real GPU driver, which is an even better check. glslangValidator for Windows comes with the
Vulkan SDK or the KhronosGroup/glslang releases on GitHub.

## Scripts (run from this folder)

| Command | What it does |
|---|---|
| `python3 gen_wrappers.py` | Regenerates every `.vsh/.fsh` wrapper in shaders/, world-1/, world1/ from the PROGRAMS table (and removes stale ones). |
| `python3 validate.py` | Expands includes like Iris does, then compiles every program, for each test profile and dimension, with glslangValidator **and** Mesa (compile + link). Also cross-checks the menu (screens, sliders, profiles, lang labels, option usage, program toggles). Exit code 0 = clean. Add new options to the PROFILES table, which includes WARM_CLEAN_REFLECTIONS to test Warm with just Reflection Cleanup added. |
| `python3 core_check.py` | Rough emulation of Iris converting legacy GLSL to core profile, then compiles. Catches names that become reserved words. |
| `python3 compare_profiles.py v2` | Preprocesses every Cool and Coolest stage of a baseline (a git tag such as `v2`, or a path to an unzipped pack's shaders folder) and of the current pack, and compares them. Programs a profile switches off are skipped. Exit code 1 if anything differs. Use it to prove a change didn't make Cool or Coolest more expensive. |
| `python3 package.py <folder>` | Builds `Coolant-<version>.zip` (shaders/ plus README.txt, ready for Iris) and a dev kit zip. Set VERSION at the top first. |
| `python3 preview.py out.png noon COOL` | Renders the synthetic test scene through shadow (Warm), gbuffers_terrain, deferred, gbuffers_water, composite (Warm) and final. Scenarios are in SCENARIOS: noon, morning, sunset, dusk, night, rain, sky, water, underwater, cave, shadows, morning_shadows, platform_shadow (a platform 20 blocks up, for the height limit), water_reflect, nether, end. |
| `python3 sheet.py out.png noon,sunset,night COOL` | Renders several scenarios for one profile into a contact sheet. The single renders are saved next to it. |
| `python3 compare_sheet.py out.png shadows,water_reflect COOL,WARM` | Renders scenarios for several profiles side by side. |

The preview pipeline emulates Iris' order: shadow pass, opaque terrain, deferred, translucent
water, composite, then mipmaps and final. Texture units: 0 gtexture or colortex0, 1 depthtex0,
2 shadowtex0, 3 colortex1, 4 depthtex1.
