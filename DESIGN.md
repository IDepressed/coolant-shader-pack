# Coolant design notes

Coolant is an original Iris shader pack for Minecraft Java 1.21.11 (Fabric, Sodium + Iris).
It goes for the look of Complementary Unbound on a very weak GPU (Radeon 820M: 2 compute units,
about 0.76 TFLOPS, shared memory). Staying cool comes first; looks come second.

There are three profiles. Cool (default) and Coolest have no shadow map and two full-screen
passes. Warm is opt-in and adds a short-range shadow map and water that reflects blocks.

## Pipeline (per frame)

0. **shadow** (Warm, Shadows on, Overworld only): terrain within Shadow Distance is drawn again
   from the sun's or moon's point of view into shadowtex0 (depth only).
1. **gbuffers (opaque)**: terrain, entities, block entities, hand, particles. Lighting and fog are
   computed right here ("forward" shading). There is no G-buffer and no deferred lighting.
   In Warm, the lighting also reads the shadow map.
2. **deferred** (full-screen pass): paints the sky, sun disc, sun glow and the cloud layer into
   pixels with no geometry (depth == 1). Everything else passes through.
3. **gbuffers (translucent)**: water, stained glass, ice, portals. Water gets sine-wave normals,
   Fresnel, sky and cloud reflections and a sun glint, all computed inline. In Warm with Block
   Reflections on, translucents also write colortex1 (water normal and reflection strength).
4. **composite** (Warm, Block Reflections on, Overworld and End; full-screen pass): screen-space
   reflections on water pixels. Every other pixel is copied through after two texture reads.
5. **final** (full-screen pass): bloom from colortex0 mipmaps (16 taps over 4 small mip levels by
   default, 12 over 3 with Warm Look),
   exposure (eye adaptation from eyeBrightnessSmooth), ACES filmic curve, saturation, vignette,
   gamma, dithering.

Render targets:
- **colortex0**, R11F_G11F_B10F (HDR, 32 bits per pixel), cleared to black. Vanilla sky geometry
  writes black, except stars (skybasic) and the moon (skytextured), which the deferred pass adds
  its sky on top of.
- **colortex1**, RGBA16, Warm with Block Reflections only (layout in lib/normals.glsl):
  r = view-space water normal (octahedral, 8 + 8 bits packed), g = reflection strength
  (Fresnel times (1 - fog), 0 for everything but water), b = the water's distance / 64,
  a = 1 so blending overwrites. Cleared to 0 every frame. Iris clears colortex1 to white by
  default, so composite.glsl sets the clear color explicitly.
- **shadowtex0**, depth, Warm with Shadows only. 1024 by 1024 by default. Iris also needs one color
  target in the shadow pass, so shadow.glsl declares `DRAWBUFFERS:0` with shadowcolor0 as R8 and
  never cleared. Without a DRAWBUFFERS line, Iris attaches shadowcolor0 and shadowcolor1 (RGBA8,
  each with a main and an alternate texture) and clears them every frame.

Frame-wide colors (sun/moon light, sky ambient, night desaturation amount, haze color in the
vertex's direction) are computed **per vertex** in `lib/env.glsl` and passed as varyings, so
pixels don't recompute them.

Without a shadow map (Cool, Coolest, and beyond Shadow Distance in Warm), direct-light "shadows"
come from the vanilla sky light level (`smoothstep(0.80, 0.965, lm.y)` in lighting.glsl). This
shades the ground under trees, overhangs and roofs, but tall things don't cast long shadows
across open ground.

## Warm: shadows

- **Coverage and cost.** Iris' orthographic shadow projection covers `shadowDistance` blocks
  around the player. With `shadowDistanceRenderMul = 1.0`, Iris only draws terrain inside a box
  reaching Shadow Distance blocks from the player into the shadow map (and limits the shadow
  render distance to 2 chunks at the default 32), so Shadow Distance controls the cost. Compared
  with 48, the same 1024² map has 50% more texels per block at the center and loses distant shadows
  earlier.
- **Distortion.** `p / (length(p) * 0.6 + 0.4)` on shadow clip-space xy, in the shadow vertex
  shader and in the lookup (both call `shadowDistortion()` in lib/shadows.glsl). Near the player,
  texels are 2.5 times denser than without it.
- **Lookup.** Four raw depth reads at texel centers (sampler2D shadowtex0), compared in the shader
  and blended bilinearly (2x2 PCF). Hardware comparison (`shadow2D`) isn't used: the height limit
  needs the caster's depth, which a comparison sampler can't return, and four raw reads give both.
- **Bias.** The lookup point is pushed off the surface along its normal by 1.5 to 4.5 shadow
  texels (more where the light grazes the surface; texel size grows with distance because of the
  distortion), plus 0.02 blocks, plus 0.03 blocks of depth bias. Surfaces without a usable normal
  or lit from all sides (leaves, plants, particles) are pushed along the light direction instead,
  plus 0.5 blocks toward the light.
- **Height limit (SHADOW_MAX_HEIGHT).** The shadow projection is orthographic, so a depth
  difference converts linearly to blocks along the light ray: `blocks = depth * 2 / |P[2][2]|`
  with P = shadowProjection. Times the light direction's world-up component, that's the vertical
  gap between caster and receiver. A tap whose gap exceeds the limit (fading from limit - 0.5 to
  limit + 1 blocks) counts as lit. It's a look choice: the casters are still drawn.
  - Tried and reverted: giving ignored taps the sky-light shading instead of full light, so jungle
    floors under high canopies stay shaded like in Cool. It leaves a hard-edged dark copy of the
    ignored shadow wherever sky light is low, including right under a platform at noon, which is
    the main case the limit exists for. The preview showed it on the pool floor under the
    floating platform. The cost of the current choice: jungle floors under canopies above the
    limit look sunnier than in Cool.
- **Range fade.** Two fades back to the sky-light shading, whichever is stronger:
  - Light space: between 75% and 92% of the shadow map's radius, so the map's edge never shows.
  - World space: Iris only draws casters inside a box reaching shadowDistance blocks from the
    player along each world axis (BoxCuller, by chunk section). With a low sun, ground far out
    along the sun's direction is close to the centre in light space (distance times
    sin(elevation)), but its casters are outside the box, so it would get full sun even under
    trees. The world fade ends at shadowDistance - margin, over 8 blocks, with
    `margin = clamp(4 / tan(elevation), 2, shadowDistance / 2)`: room for casters about 4 blocks
    up. At midday it ends near 29 blocks (the light-space fade wins), at 20 degrees near 21.
- **Enclosed spaces.** Inside the range, direct light = shadow visibility times
  `smoothstep(0.55, 0.85, skyLight)`, so caves and interiors stay dark even where the shadow map
  (which only holds terrain within range) says lit.
- **Programs without lookups.** gbuffers_basic (lines) and gbuffers_weather (rain and snow, which
  have heavy overdraw) define NO_SHADOW_LOOKUP and keep the sky-light shading.
- **Alpha test.** The shadow fragment shader writes the texture alpha and has no discard of its
  own. Iris adds the test from that alpha: 0.5 for Sodium's cutout shadow pass (same as the main
  cutout pass, so leaves cast the shape they show), 0.1 for entities, and none for solid terrain,
  which keeps early depth testing in the shadow pass.
- **Casters.** Terrain only by default. Mob Shadows switches `shadowEntities` and `shadowPlayer`
  on. Never translucents (`shadowTranslucent=false`; water is also moved off-screen in the shadow
  vertex shader) and never block entities. Iris' defaults include translucents, entities and
  block entities, so every one of these is set explicitly.
- **Waving.** The shadow vertex shader runs the same wind function as gbuffers, in world space
  via shadowModelViewInverse, so swaying leaves and plants cast matching shadows.
- **Nether and End.** No shadow program in world-1/ and world1/, and the lookup is compiled out
  there (NETHER and END defines).

## Warm: water block reflections (WATER_SSR)

- gbuffers_water writes colortex1 only when WATER_SSR is on (`DRAWBUFFERS:01` inside `#ifdef`).
- composite.glsl, for pixels with reflection strength above 0.004 and the camera not underwater:
  1. Rebuild the view position from depthtex0. Skip the pixel unless its distance matches the
     water's stored distance (within 0.05 blocks + 0.2%). Particles, rain, block outlines and
     see-through held items are drawn after the water without touching colortex1, and this keeps
     reflections off them. Water farther than 64 blocks keeps only the sky reflection (fading
     from 48 to 64).
  2. On upward-facing water, the reflection normal is halfway between straight up and the wave
     normal, so reflected blocks stay readable. Sides of flowing water and waterfalls keep their
     own normal.
  3. March the reflected ray up to 40 blocks in 16 equal screen-space steps, clipped to the
     screen edge, with perspective-correct depth. It hits when it's behind depthtex1 (opaque
     depth) by less than the step's depth span plus 0.5 blocks. 4 binary refinement steps.
     depthtex1 includes the solid hand, so surfaces closer than 1 block never count as hits.
  4. Confidence fades within 7% of a screen edge and by up to 60% along the ray.
  5. `color = mix(color, hit, confidence * min(1.6 * strength, 1) * distanceFade)`. The 1.6 makes
     reflections a little stronger than physically correct so blocks are easy to see.
- **Reflection Cleanup (SSR_CLEANUP)** is off by default. It carries the depth gap from the
  already-sampled hit through refinement and skips treating near-hand samples as hits there.
  Confidence falls over the next quarter block when the remaining gap exceeds the final ray
  depth interval plus 0.05 blocks. This fades streaks at depth edges into the original reflection
  with the same sample count. Thin details can also fade.
- With Block Reflections on, shaders.properties sets `rain.depth=true` so rain and snow write
  depth and fail the distance check. Iris discards rain pixels below 0.1 alpha, so only the
  visible streaks write depth.
- Full resolution on purpose. A half-resolution trace needs another full-screen pass to blend it
  back in, which only pays off when water fills most of the screen.
- Possible later savings, not done: colortex1 could shrink to RG16 (normal + distance) if
  composite recomputed Fresnel and fog, with `blend.gbuffers_water.colortex1=off`; and moving the
  reflections into final would remove a full-screen pass, but reflections would then miss the
  bloom, and final samples a mipmapped colortex0 (reflection lookups must force mip level 0).
- Limits: only what's on screen can be reflected. Elsewhere the water keeps its sky and cloud
  reflection from gbuffers_water.

## Warm Look (WARM_LOOK)

- In the Overworld, the existing twilight light and sky blends use softer amber sunlight and a
  muted lavender shade. The shared sky function also carries the palette into haze and reflected sky.
- Downward faces get a small warm tint in their existing sky ambient light. Sky light and vertex AO
  still control how much fill reaches a surface.
- With Bloom on, the final pass uses 12 taps over mip levels 2 through 4. A soft brightness cutoff
  on the blurred result limits the additive glow to bright areas while preserving the base scene.
  The pass still generates the same mipmaps.

## Iris behaviors this pack relies on (checked in the Iris 1.21.11 source)

Checked against github.com/IrisShaders/Iris, branch `1.21.11`, commit 0a1fcaa (2026-09-19).
Paths below are under `common/src/main/java/net/irisshaders/iris/`.

- `program.<name>.enabled=<option>` in shaders.properties disables a program, and Iris treats it
  as missing. Root programs are named without a "world0/" prefix (`program.shadow.enabled`);
  dimension programs include the folder (`program.world1/composite.enabled`).
- shaders.properties is run through the preprocessor with the option macros, so `#ifdef` works there.
- Shadow render targets are only created if some program samples a shadow texture or
  `shadow.enabled=true`, and the shadow pass is skipped without them. Cool and Coolest have no
  shadow pass.
- Render targets are created lazily, the first time a program uses them, so colortex1 only
  exists with Block Reflections on.
- Program sources go through the C preprocessor (keeping comments) before `DRAWBUFFERS` and
  `const` directives are read, so directives in inactive `#ifdef` branches are ignored.
- Buffer directives (format, clear, clear color) are read from the fragment source of every
  enabled program, including composite.
- Default clear colors: colortex0 = fog color, colortex1 = white, others = transparent black.
- Boolean options are only recognized from `#define` lines used with `#ifdef` / `#ifndef`
  (not `#if defined`). shadow.glsl has an `#ifdef SHADOW_ENTITIES` block for that reason.
- `shaderpack/option/ProfileSet.java` parses a bare boolean option as true and `!OPTION` as
  false. Both new switches are listed explicitly in all profiles so choosing a profile sets them
  to its defaults.
- An explicit `shadowDistanceRenderMul` sets the shadow render distance to
  (shadowDistance * mul + 15) / 16 chunks and culls shadow geometry outside a box reaching
  shadowDistance * mul blocks from the player.
- shadowtex0 returns raw depth unless `shadowHardwareFiltering` is set (it isn't).
- Alpha tests Iris injects: Sodium terrain cutout and shadow cutout 0.5, shadow solid none,
  translucent terrain any alpha above 0, entities, particles and weather 0.1
  (SodiumPrograms.getAlphaTest, ShaderKey).
- Rain and snow only write depth if the pack sets `rain.depth=true` (MixinRenderTypes).
- depthtex1 is copied when translucents begin, after the solid hand is drawn, so it includes
  the hand.
- Dimension folders don't fall back to root programs, so world1/ (End) has its own composite
  wrapper. world-1/ (Nether) has none on purpose: water can't exist there, so gbuffers_water
  doesn't write colortex1 in the Nether either.
- A shadow program without a DRAWBUFFERS directive draws to shadowcolor0 and shadowcolor1. An
  empty `DRAWBUFFERS:` would crash: Iris' depth-only shadow framebuffer still attaches
  shadowcolor0, which only exists if something creates it. Shadow depth is cleared every frame
  separately from the shadowcolor clears, and `shadowcolorNFormat` / `shadowcolorNClear` are read
  from the shadow program.
- The solid hand is drawn before translucent terrain, so water behind it fails the depth test.
  The translucent hand is drawn after all translucents, just before composite
  (mixin/MixinLevelRenderer.java).

## Files

| File | What it does |
|---|---|
| `shaders/lib/settings.glsl` | Every menu option with its default (Cool profile values). |
| `shaders/lib/shadow_settings.glsl` | Shadow map resolution, distance, render multiplier, distortion strength (Warm). |
| `shaders/lib/common.glsl` | Shared uniforms, sRGB->linear, hashes, value noise. |
| `shaders/lib/sky.glsl` | Time-of-day factors, sun/moon/ambient colors, `skyColorFrom()`, `cloudLayer()`, End sky and stars. |
| `shaders/lib/lighting.glsl` | `blockLighting()` (torches, held light), `skyLighting()` (sun/moon/sky, fake shadows, cave minimum light), `shadeSurface()`, and in Warm `directVisibility()`. |
| `shaders/lib/shadows.glsl` | `shadowDistortion()` and `shadowLookup()` with the height limit (Warm). |
| `shaders/lib/normals.glsl` | Octahedral normal encoding for colortex1 (Warm). |
| `shaders/lib/fog.glsl` | `fogTint()` (per vertex), `applyFog()`, and `fogAmount()` for the reflection strength. |
| `shaders/lib/env.glsl` | Per-vertex frame-wide colors (varyings envSun, envAmbient, envFog, envNight). |
| `shaders/lib/water.glsl` | Wave normals, Fresnel, reflections, sun glint, water body color. |
| `shaders/program/*.glsl` | The real programs. Sections are selected with VERTEX_SHADER / FRAGMENT_SHADER. `shadow.glsl` and `composite.glsl` are Warm-only. |
| `shaders/*.vsh/.fsh`, `world-1/`, `world1/` | Tiny generated wrappers (version, defines, one include). Regenerate with `tools/gen_wrappers.py` after editing its PROGRAMS table. Dimension defines: OVERWORLD, NETHER, END. |
| `shaders/block.properties` | Block IDs: 10001 water, 10002 leaves, 10003 small plants, 10004/10005 tall plant lower/upper half, 10006 fully emissive, 10007 bright-parts emissive, 10008 nether portal. |
| `shaders/shaders.properties` | clouds=off, oldLighting=false, separateAo=true, sun=false, program toggles, shadow casters, menu screens, sliders, profiles. |
| `shaders/lang/en_US.lang` | Menu labels and tooltips. |

## Heat ratings in the menu

Every label in lang/en_US.lang ends with "Heat:" and a rating (Basically none, Low, Medium, High),
colored green, yellow, gold and red with § codes. Iris reads lang files as UTF-8, and
Minecraft's text renderer applies the codes. The ratings are estimates from the work each effect
adds on the 820M, not measurements:
- Basically none: changes a constant in math that runs anyway, or a few operations per pixel
  (strength/color/amount sliders, Held Light, Waves, Vignette, Shadow Height Limit). Warm Look
  adds a little lighting math and uses fewer bloom taps when Bloom is on.
- Low: noise or vertex math in passes that already run, or a small part of the shadow cost
  (Clouds, Clouds in Water, Waving Plants/Leaves, Mob Shadows, Shadow Sharpness). Reflection
  Cleanup adds math when tracing block reflections and reuses the same samples.
- Medium: Bloom (mipmaps of the whole screen every frame plus 12 to 16 texture reads per pixel) and
  Block Reflections (an extra full-screen pass plus ray steps on water pixels).
- High: Shadows (the nearby world is drawn a second time every frame). Shadow Distance and Shadow
  Sharpness label their values "less heat" / "more heat" relative to the default.
- Profiles say "least heat", "a bit more", "much more" instead, because even Coolest does more
  work than shaders off, and the ratings above are per option.

Iris details this relies on: boolean switches always show plain On/Off (no value labels), so a
switch's rating goes in its name; sliders and lists can label each value with
`value.<option>.<value>`, using the value exactly as written in the option's list (e.g. `32.0`).
Labels that don't fit are cut off with "...", so every screen uses `screen.columns=1` /
`screen.<NAME>.columns=1`. With Auto GUI scale on a 1920 by 1200 screen (scale 5), the tightest label
(Shadow Distance with its value) still has about 76 GUI pixels to spare. tools/validate.py checks
that every value label names a real value.

## Profiles

- **Cool** (default): everything in settings.glsl as written (SHADOWS and WATER_SSR off).
- **Coolest**: also turns off CLOUDS, BLOOM, WATER_WAVES, WATER_CLOUD_REFLECTIONS, WAVING_PLANTS,
  WAVING_LEAVES.
- **Warm**: Cool plus SHADOWS, WATER_SSR, and WARM_LOOK. SSR_CLEANUP is an opt-in Water setting.
- Every profile lists SHADOWS, WATER_SSR, WARM_LOOK, and SSR_CLEANUP explicitly, so switching
  profiles always resets them.

## Verification status

- Every program compiles with zero errors in glslangValidator and in Mesa's GLSL compiler
  (llvmpipe, OpenGL compatibility) for seven test profiles (Cool, Coolest, everything off, Warm,
  Warm with Reflection Cleanup, Warm with every extra on, Warm with its extras at minimum) in all three dimensions
  (`tools/validate.py`). An emulation of Iris' conversion to core-profile GLSL also compiles
  (`tools/core_check.py`).
- Cool and Coolest preprocess to exactly the same code as v2, stage by stage
  (`tools/compare_profiles.py`, 252 of 252 identical). With the program toggles and lazily created
  targets above, they also have the same passes and render targets as v1.
- A synthetic scene was rendered through the real programs, including an emulated shadow pass and
  composite pass (`tools/preview.py`). `previews/baseline_cool.png` is v1 on Cool,
  `previews/cool_vs_warm.png` compares Cool, Warm and Warm without the height limit, and
  `previews/warm_scenes.png` shows Warm at night, in rain, underwater, at sunset, and in the
  Nether and End.
- **Not yet run inside Minecraft.** Iris behaviors that haven't been seen working in-game yet:
  - DRAWBUFFERS comments and `const` directives are found inside `#include`d files.
  - `colortex0Format` / `colortex0ClearColor` are read from inside a comment block.
  - `colortex0MipmapEnabled` in final generates mipmaps for the bloom.
  - `separateAo=true` puts terrain AO in the vertex color alpha.
  - `renderStage` with the MC_RENDER_STAGE_STARS / MOON macros identifies stars and the moon.
  - Iris injects the alpha test for cutout geometry (the terrain shader has no manual `discard`,
    on purpose, so solid terrain keeps early depth testing).
  - Warm: the program toggles switch the shadow and composite passes on and off with the profile.
  - Warm: the sign conventions of shadowModelView / shadowProjection match the preview's
    emulation (shadows land on the correct side, the height limit hides the right shadows).
  - Warm: chunks beyond Shadow Distance are skipped in the shadow pass.
  - Warm: colortex1 is cleared to 0 (no reflections on non-water pixels).
  - Warm: the distance check keeps reflections off particles, rain and held items over water.

## Working on the pack

- Cool and Coolest must not get more expensive. After every change, run
  `python3 tools/compare_profiles.py v2` (or the latest release tag) and expect 0 different.
  It also accepts a path to an unzipped pack's shaders folder. CONTRIBUTING.md has the full
  workflow.
- Before relying on an Iris behavior, check it in the Iris source or docs and add it to the list
  above.
- New options go in settings.glsl, shaders.properties and lang/en_US.lang. New programs go in the
  PROGRAMS table of tools/gen_wrappers.py. Then run validate.py and core_check.py (zero errors)
  and look at a few preview renders. tools/README.md has the commands.
