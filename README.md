# Coolant

A lightweight [Iris](https://irisshaders.dev) shader pack for Minecraft Java 1.21.11 (Fabric + Sodium + Iris),
made for laptops with weak integrated graphics. It goes for a soft, warm, Complementary-style look
while keeping the GPU (and the laptop) as cool as possible. The target is an AMD Radeon 820M
(2 compute units) at 1920 by 1200.

![Test-scene renders: Cool, Warm, and Warm with the height limit off](previews/cool_vs_warm.png)

*Renders of a synthetic test scene made with `tools/preview.py`, not in-game screenshots. Columns:
Cool, Warm, Warm with the shadow height limit off. Rows: midday shadows, morning shadows, a
platform 20 blocks up (the height limit hides its shadow), water reflecting a tower.*

## Status

Version 2. Every shader program compiles without errors in two GLSL compilers, for every profile in
all three dimensions, and the test scene renders correctly. **It hasn't been confirmed inside
Minecraft yet.** If you try it, please report what you see (see [Reporting problems](#reporting-problems)).

## Profiles

Pick one in Shader Pack Settings > Profile. Every setting in the menu also shows a heat rating
(Basically none, Low, Medium, High).

| Profile | What you get | Heat |
|---|---|---|
| Coolest | The lightest look: no clouds, bloom, waves or swaying plants | least |
| Cool (default) | Clouds, bloom, water waves and cloud reflections, swaying plants and leaves | a bit more |
| Warm | Cool plus real sun and moon shadows near you, water that reflects blocks, and Warm Look colors and bloom | much more |

Warm's shadows have two limits you can set: **Shadow Distance** (32 blocks by default, which
concentrates shadow detail near you and controls cost) and **Shadow Height Limit** (shadows from
blocks more than that many blocks above the surface they fall on aren't drawn).

## Install

1. Install Fabric, Sodium and Iris for Minecraft 1.21.11.
2. Download this pack: use a Coolant zip from the [Releases](../../releases) page if there is one,
   or click **Code > Download ZIP** on this page. Iris finds the `shaders` folder inside either zip.
3. In Minecraft: Options > Video Settings > Shader Packs > Open Shader Pack Folder. Put the zip
   there without unzipping it.
4. Select the pack in the Shader Packs screen and click Apply.

[README.txt](README.txt) is the full player guide (it's also inside the release zip): every
setting, a heat test you can run, and troubleshooting. An FPS cap (for example 40) makes the biggest
difference to heat of anything.

## Working on Coolant

Start with [CONTRIBUTING.md](CONTRIBUTING.md). It covers setup, the workflow every change goes
through, the rules (Cool and Coolest must never get more expensive), how to add options, how to
make a release, and what's still untested.

| File | What it's for |
|---|---|
| [CONTRIBUTING.md](CONTRIBUTING.md) | Start here: setup, workflow, rules, release steps, open work |
| [DESIGN.md](DESIGN.md) | How the pack works, pass by pass, and every Iris behavior it relies on (checked in Iris' source) |
| [tools/README.md](tools/README.md) | The test tools: compile checks, profile comparison, preview renderer, packaging |
| [AGENTS.md](AGENTS.md) | Instructions for AI coding agents (OpenAI Codex, Claude Code and others): setup, rules, commands, review rules |
| [CLAUDE.md](CLAUDE.md) | Points Claude Code at AGENTS.md |
| [README.txt](README.txt) | The player guide |

## Reporting problems

Open an [issue](../../issues) with:
- a screenshot, the profile you were using, and your GPU;
- if the pack fails to load: press **Ctrl+D** in the Shader Packs screen to turn on Iris' debug mode,
  select the pack again, and copy the error it shows;
- the lines mentioning "shader", "Iris" or "Coolant" from `logs/latest.log` in your Minecraft (or
  launcher instance) folder.

## License

[MIT](LICENSE). Coolant is original code. It's inspired by the look of Complementary Unbound, but it
isn't affiliated with Complementary, Iris, Sodium or Mojang.
