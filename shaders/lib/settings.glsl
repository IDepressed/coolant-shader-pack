/*
    Coolant - settings

    Every option here shows up in the in-game menu:
    Options > Video Settings > Shader Packs > Shader Pack Settings.
    The values written below are the defaults of the "Cool" profile.
*/

// ---------- Lighting ----------
#define SUN_STRENGTH 1.0 // [0.5 0.6 0.7 0.8 0.9 1.0 1.1 1.2 1.3 1.4 1.5]
#define AMBIENT_STRENGTH 1.0 // [0.5 0.6 0.7 0.8 0.9 1.0 1.1 1.2 1.3 1.4 1.5]
#define TORCH_STRENGTH 1.0 // [0.5 0.6 0.7 0.8 0.9 1.0 1.1 1.2 1.3 1.4 1.5]
#define EMISSIVE_STRENGTH 1.0 // [0.5 0.75 1.0 1.25 1.5 2.0]
#define MIN_LIGHT 1.0 // [0.0 0.5 1.0 1.5 2.0 3.0 4.0]
#define HAND_LIGHT // Holding a light source lights up the area around you.

// ---------- Sky and fog ----------
#define CLOUDS // Soft clouds drawn as part of the sky.
#define CLOUD_AMOUNT 1.0 // [0.25 0.5 0.75 1.0 1.25 1.5 2.0]
#define STAR_BRIGHTNESS 1.0 // [0.0 0.5 1.0 1.5 2.0]
#define FOG_DENSITY 1.0 // [0.0 0.25 0.5 0.75 1.0 1.25 1.5 2.0]

// ---------- Water ----------
#define WATER_WAVES // Animated waves on water surfaces.
#define WAVE_STRENGTH 1.0 // [0.25 0.5 0.75 1.0 1.25 1.5 2.0]
#define WATER_OPACITY 0.65 // [0.3 0.4 0.5 0.6 0.65 0.7 0.8 0.9]
#define WATER_CLOUD_REFLECTIONS // Clouds show up in water reflections.

// ---------- Color and glow ----------
#define EXPOSURE 1.0 // [0.6 0.7 0.8 0.9 1.0 1.1 1.2 1.3 1.4 1.6 1.8 2.0]
#define SATURATION 1.1 // [0.8 0.9 1.0 1.1 1.2 1.3]
#define BLOOM // Soft glow around bright light sources.
#define BLOOM_STRENGTH 1.0 // [0.25 0.5 0.75 1.0 1.25 1.5 2.0]
#define VIGNETTE // Slightly darker screen corners.
//#define WARM_LOOK // Warm's dusk colors, ambient fill and highlight bloom.

// ---------- Waving plants ----------
#define WAVING_PLANTS // Grass, flowers and crops sway in the wind.
#define WAVING_LEAVES // Leaves sway in the wind.
#define WAVING_SPEED 1.0 // [0.5 0.75 1.0 1.25 1.5 2.0]

// ---------- Warm profile extras (off in Cool and Coolest) ----------
//#define SHADOWS // Real sun and moon shadows. The most expensive effect in this pack.
#define SHADOW_MAX_HEIGHT 16 // [0 4 8 16 32]
//#define SHADOW_ENTITIES // Mobs and players cast shadows too.
//#define WATER_SSR // Water reflects nearby blocks (screen-space reflections).
//#define SSR_CLEANUP // Fade block reflection hits that cross a large depth jump.
