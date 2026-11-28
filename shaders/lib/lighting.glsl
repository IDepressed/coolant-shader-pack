/*
    Coolant - lighting.
    No shadow maps: "shadows" come from Minecraft's own sky light level,
    which drops under trees, overhangs and roofs. That's the main reason
    this pack is so much lighter than packs with real shadows.
*/

const vec3 TORCH_COLOR = vec3(1.00, 0.56, 0.26);

#if defined SHADOWS && !defined NETHER && !defined END
#include "/lib/shadow_settings.glsl"
#include "/lib/shadows.glsl"

// Direct sun/moon visibility for the current pixel (set by shadeSurface / sceneLighting)
float gDirectVisibility = 1.0;

float directVisibility(vec3 viewPos, vec3 normal, bool hasNormal, vec2 lm, float foliage) {
    float skyShade = smoothstep(0.80, 0.965, lm.y);     // the sky-light shading used without shadows
    #if defined FRAGMENT_SHADER && !defined NO_SHADOW_LOOKUP
        vec3 L = normalize(shadowLightPosition);
        bool wrapLit = !hasNormal || foliage > 0.5;      // lit even where the sun only grazes
        if (wrapLit || dot(normal, L) > 0.0) {
            vec2 s = shadowLookup(viewPos, hasNormal ? normal : L, wrapLit ? 0.5 : 0.0);
            float enclosed = smoothstep(0.55, 0.85, lm.y);  // keeps indoor areas and caves dark
            return mix(skyShade, s.x * enclosed, s.y);
        }
    #endif
    return skyShade;
}
#endif

// Vanilla lightmap coordinates -> 0..1 (x = block light, y = sky light)
vec2 lightmapCoord(vec2 lm) {
    return clamp((lm - 0.03125) * 1.0667, 0.0, 1.0);
}

float blockLightCurve(float b) {
    return b * b * b * 1.60 + b * 0.05;
}

// Light from torches, lanterns, glowstone... (and the item in your hand)
vec3 blockLighting(vec2 lm, float ao, vec3 viewPos) {
    float blockLight = lm.x;
    #ifdef HAND_LIGHT
        float held = max(float(heldBlockLightValue), float(heldBlockLightValue2));
        if (held > 0.5) {
            blockLight = max(blockLight, clamp((held - length(viewPos)) / 15.0, 0.0, 1.0));
        }
    #endif
    return TORCH_COLOR * blockLightCurve(blockLight) * TORCH_STRENGTH * mix(1.0, ao, 0.6);
}

// Light from the sun, moon and sky (or the Nether/End ambience)
// normal:     view-space surface normal (ignored when hasNormal is false)
// lm:         0..1 lightmap (x = block light, y = sky light)
// ao:         ambient occlusion, 0..1
// foliage:    1 for leaves and plants (soft, wrap-around lighting)
// sunLight, skyAmbient: this frame's light colors (computed per vertex, see env.glsl)
vec3 skyLighting(vec3 normal, bool hasNormal, vec2 lm, float ao, float foliage, vec3 sunLight, vec3 skyAmbient) {
    float upness = hasNormal ? dot(normal, upDir()) : 0.4;
    vec3 light = vec3(0.0);

    #if defined NETHER
        vec3 netherAmb = mix(vec3(0.20, 0.10, 0.06), toLinear(fogColor) * 1.2, 0.5) * 0.55;
        light += netherAmb * (0.80 + 0.20 * upness) * ao * AMBIENT_STRENGTH;
    #elif defined END
        vec3 endAmb = vec3(0.32, 0.26, 0.46) * 0.30;
        light += endAmb * (0.65 + 0.35 * upness) * ao * AMBIENT_STRENGTH;
    #else
        // Sun or moon
        vec3 L = normalize(shadowLightPosition);
        float NdotL = hasNormal ? dot(normal, L) : 0.5;
        float diffuse = clamp(NdotL, 0.0, 1.0);
        diffuse = mix(diffuse, 0.45 + 0.35 * abs(NdotL), foliage);
        #ifdef SHADOWS
            float skyAccess = gDirectVisibility;                // from the shadow map
        #else
        float skyAccess = smoothstep(0.80, 0.965, lm.y);    // faked shadows
        #endif
        light += sunLight * diffuse * skyAccess * mix(1.0, ao, 0.25);

        // Sky light (brighter on surfaces facing up)
        #ifdef WARM_LOOK
            // Blend in warm ground bounce at the same luminance as sky light.
            float groundAmount = clamp(-upness, 0.0, 1.0) * 0.22;
            vec3 groundAmbient = luma(skyAmbient) * vec3(1.35, 0.955, 0.415);
            skyAmbient = mix(skyAmbient, groundAmbient, groundAmount);
        #endif
        light += skyAmbient * (0.72 + 0.28 * upness) * (lm.y * lm.y) * ao;

        // A little light in caves so they're not pitch black (follows the vanilla Brightness slider)
        light += vec3(0.55, 0.65, 1.00) * 0.06 * MIN_LIGHT * (0.5 + screenBrightness) * ao * (1.0 - lm.y);
    #endif

    light += vec3(0.30, 0.34, 0.40) * nightVision * 0.6;
    return light;
}

// Total light (used where colors don't matter much, like the water body)
vec3 sceneLighting(vec3 normal, bool hasNormal, vec2 lm, float ao, float foliage, vec3 viewPos,
                   vec3 sunLight, vec3 skyAmbient) {
    #if defined SHADOWS && !defined NETHER && !defined END
        gDirectVisibility = directVisibility(viewPos, normal, hasNormal, lm, foliage);
    #endif
    vec3 light = blockLighting(lm, ao, viewPos) + skyLighting(normal, hasNormal, lm, ao, foliage, sunLight, skyAmbient);
    return light * (1.0 - darknessFactor * 0.6);
}

// Final lit color of a surface. At night, moonlit colors fade toward a soft blue-gray
// (like your eyes in the dark), while torch-lit colors stay warm.
vec3 shadeSurface(vec3 base, vec3 normal, bool hasNormal, vec2 lm, float ao, float foliage, vec3 viewPos,
                  vec3 sunLight, vec3 skyAmbient, float nightAmount) {
    #if defined SHADOWS && !defined NETHER && !defined END
        gDirectVisibility = directVisibility(viewPos, normal, hasNormal, lm, foliage);
    #endif
    vec3 skyLit = mix(base, vec3(luma(base)) * vec3(0.78, 0.92, 1.18), nightAmount);
    vec3 col = base * blockLighting(lm, ao, viewPos)
             + skyLit * skyLighting(normal, hasNormal, lm, ao, foliage, sunLight, skyAmbient);
    return col * (1.0 - darknessFactor * 0.6);
}
