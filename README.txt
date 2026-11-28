COOLANT - a lightweight shader pack inspired by the look of Complementary Unbound
Built for weak laptop GPUs (like the Radeon 820M). Minecraft Java 1.21.11 with Iris + Sodium.
Original code under the MIT license. Not affiliated with Complementary.


INSTALL
1. In Minecraft: Options > Video Settings > Shader Packs > Open Shader Pack Folder.
2. Put Coolant-v2.zip in that folder. Don't unzip it. If the older Coolant.zip
   is there, delete it (Cool and Coolest are the same in both).
3. Back in the Shader Packs screen, click Coolant-v2, then Apply.

Keys: K = shaders on/off, R = reload shaders, O = open the shader screen.


PROFILES  (Shader Packs > Shader Pack Settings > Profile)
- Cool (default): clouds, bloom glow, water waves, swaying plants.
- Coolest: turns those four off for the least GPU work.
- Warm: Cool plus real shadows, water that reflects blocks, and Warm Look.
  Runs noticeably hotter than Cool. Use it when you don't mind that,
  like when you're plugged in at a desk.
Every effect also has its own switch or slider in the same menu.


HEAT RATINGS  (shown next to every setting in Shader Pack Settings)
Each setting says "Heat:" and how much hotter it makes the laptop when it's on.
They're estimates from how much work each effect adds, not measurements. The
heat test below measures your laptop.
- Basically none: every strength, color and amount slider, Held Light, Waves,
  Vignette, Shadow Height Limit.
- Low: Clouds, Clouds in Water, Waving Plants, Waving Leaves, Mob Shadows,
  Shadow Sharpness.
- Medium: Bloom, Block Reflections.
- High: Shadows. Shadow Distance sets how high: its values say "less heat" or
  "more heat" compared with the default.


WARM SETTINGS  (Shader Pack Settings > Shadows (Warm), and Water)
- Shadow Distance (32 / 48 / 64 / 96 blocks, default 32): how far from you
  shadows are drawn. This is the setting that controls their cost. Shadows fade
  out a little before it (sooner when the sun is low), and the regular
  Cool-style shading takes over. The shorter default makes nearby shadows sharper
  and draws less terrain. Try 48 if you prefer a longer reach.
- Shadow Height Limit (4 / 8 / 16 / 32 / Off, default 16): shadows from blocks
  more than this many blocks above the surface they fall on aren't drawn. That
  includes giant jungle tree tops, so jungle floors look sunnier than in Cool.
  Use 32 or Off if you'd rather keep those. This is a look choice. It doesn't
  save GPU work.
- Shadow Sharpness (512 / 1024 / 1536, default 1024): higher is sharper and
  costs more.
- Mob Shadows (off by default): mobs and players cast shadows too.
- Block Reflections (Water screen, on in Warm): water reflects blocks that are
  on screen. Things off screen or behind you show the sky reflection instead.
- Reflection Cleanup (Water screen, off by default): fades uncertain hits near
  depth edges, reducing streaks when Block Reflections is on. Heat: Low.
- Warm Look (Color and Glow screen, on in Warm): softer amber and lavender at
  dusk, a little warmth under ledges, and tighter bloom around bright objects
  when Bloom is on. Heat: Basically none.

FIRST TIME ON WARM  (a quick check, since Warm hasn't been tested in-game yet)
1. At noon, trees and walls near you cast shadows on the side away from the sun.
2. At midday, shadows fade before the default 32-block range without a hard edge.
3. Water by a shore reflects the blocks behind it.
4. Nothing except water looks mirrored.
If any of these fail, switch back to Cool and report it with a screenshot
(see IF SOMETHING GOES WRONG).


THE SETTINGS THAT MATTER MOST FOR HEAT  (Options > Video Settings)
- Max Framerate: 30 to 40. This matters more than anything in the pack.
  Without a cap, any pack (even vanilla Minecraft) runs the GPU at 100% and the
  laptop heats up. A lighter pack only runs cooler when the framerate is capped.
- Render Distance: about 8.
- If it's still warm: play fullscreen at 1280 by 800. That's less than half the
  pixels of the laptop's 1920 by 1200 screen, and shader work scales with pixels.
- Windows: Settings > System > Power & battery > Power mode > Best power efficiency.


HEAT TEST  (to check it actually helps)
Use a singleplayer creative test world. For each run:
 1. Type  /time set noon  and  /weather clear , stand in the same spot, look the same way.
 2. Max Framerate 30. Wait 2 minutes.
 3. Write down the GPU % from Task Manager (Ctrl+Shift+Esc > Performance > GPU 0).
    If you install HWiNFO, also write down "CPU Package Power" (watts).
Do five runs: shaders off (press K), Complementary Unbound on Potato,
Coolant on Coolest, Coolant on Cool, and Coolant on Warm.
Success: Coolant Cool holds 30 FPS with GPU use well below 100%, and lands much
closer to "shaders off" than to Complementary Potato. Warm will be higher than
Cool; the numbers show you how much the shadows and reflections cost on your
laptop. If Warm is too hot, try turning Block Reflections off.


IF SOMETHING GOES WRONG
- If the pack fails to load, Iris shows an error message. Take a screenshot.
  For the full compile errors, press Ctrl+D in the Shader Packs screen to turn
  on Iris' debug mode, then select the pack again.
- The full log is logs/latest.log in your Minecraft folder (or in the instance
  folder if you use a launcher like the Modrinth App or Prism). The useful part is
  any lines mentioning "shader", "Iris" or "Coolant".
- For a visual bug (black, white or missing objects), take a screenshot and note
  what you were looking at and the time of day.
- If only Warm has a problem, switch back to Cool (it doesn't use the shadow or
  reflection code at all).
- Report problems on the project's GitHub page under Issues
  (github.com/IDepressed/coolant-shader-pack/issues), with the screenshot, the
  log lines, your GPU, and which profile you were using.


WHAT'S DIFFERENT FROM COMPLEMENTARY UNBOUND  (on purpose, to stay cool)
- In Cool and Coolest there are no real shadows. Shade comes from Minecraft's
  own sky light, so ground under trees and roofs is shaded, but tall things
  don't cast long shadows across open ground. Warm adds real shadows, but only
  within Shadow Distance, with simple soft edges.
- Clouds are one soft, flat layer, not 3D volumetric clouds.
- In Cool and Coolest, water reflects the sky and clouds, not nearby blocks.
  Warm adds block reflections for things on screen. There's no refraction.
- No light rays, no colored block lighting, no extra ambient occlusion pass.


FOR TINKERING
shaders/lib/settings.glsl   all options and their defaults
shaders/lib/sky.glsl        sky, sun, clouds and time-of-day light colors
shaders/lib/lighting.glsl   sun, sky and torch lighting
shaders/lib/fog.glsl        haze, underwater and lava fog
shaders/lib/water.glsl      waves and reflections
shaders/lib/shadows.glsl    shadow lookup and height limit (Warm)
shaders/program/shadow.glsl     the shadow pass (Warm)
shaders/program/composite.glsl  water block reflections (Warm)
shaders/program/            the actual programs (the .vsh/.fsh files only include these)
