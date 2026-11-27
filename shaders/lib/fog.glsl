/*
    Coolant - fog. Needs sky.glsl (the fog takes its color from the sky).
*/

vec3 waterFogColor() {
    float day = dayFactor(sunElevation());
    vec3 c = vec3(0.012, 0.075, 0.110) * mix(0.12, 1.0, day) * mix(0.25, 1.0, eyeSkyLight());
    return c * (1.0 - rainStrength * 0.4);
}

// Color of the haze in the direction of viewPos (Overworld). Programs call this per vertex.
vec3 fogTint(vec3 viewPos, vec3 up, vec3 sunDir, float sunElev) {
    #if defined NETHER || defined END
        return vec3(0.0);
    #else
        vec3 dir = viewPos * inversesqrt(max(dot(viewPos, viewPos), 1e-8));
        return skyColorFrom(dir, up, sunDir, sunElev, false, false) * mix(0.10, 1.0, eyeSkyLight());
    #endif
}

// tint: the fogTint() value for this fragment (interpolated from the vertices)
vec3 applyFog(vec3 color, vec3 viewPos, vec3 tint) {
    float dist = length(viewPos);

    if (isEyeInWater == 1) {
        // Underwater: red is absorbed first, then everything fades into the water color
        color *= exp(-vec3(0.35, 0.10, 0.06) * (dist + 2.0));
        return mix(color, waterFogColor(), 1.0 - exp(-dist * 0.07));
    }
    if (isEyeInWater == 2) {
        return mix(color, vec3(1.0, 0.30, 0.04) * 1.5, 1.0 - exp(-dist * 0.9));
    }
    if (isEyeInWater == 3) {
        return mix(color, vec3(0.62, 0.70, 0.80), 1.0 - exp(-dist * 0.6));
    }

    #if defined NETHER
        float f = 1.0 - exp(-dist * 0.010 * FOG_DENSITY);
        f = max(f, smoothstep(far * 0.50, far * 0.95, dist));
        color = mix(color, toLinear(fogColor) * 0.55, f);
    #elif defined END
        float f = 1.0 - exp(-dist * 0.004 * FOG_DENSITY);
        f = max(f, smoothstep(far * 0.60, far * 0.98, dist));
        color = mix(color, vec3(0.030, 0.018, 0.045), f);
    #else
        float density = (0.0011 + rainStrength * 0.0070) * FOG_DENSITY;
        float f = 1.0 - exp(-dist * density);
        // Always fade out at the edge of render distance so chunk borders stay hidden
        f = max(f, smoothstep(far * 0.62, far * 0.98, dist));
        color = mix(color, tint, f);
    #endif

    float dark = max(blindness, darknessFactor);
    if (dark > 0.0) color *= 1.0 - dark * smoothstep(2.0, 9.0, dist);
    return color;
}

#ifdef WATER_SSR
// How much distance fog covers a surface (0..1), matching applyFog (used to fade block reflections)
float fogAmount(float dist) {
    #if defined NETHER
        return max(1.0 - exp(-dist * 0.010 * FOG_DENSITY), smoothstep(far * 0.50, far * 0.95, dist));
    #elif defined END
        return max(1.0 - exp(-dist * 0.004 * FOG_DENSITY), smoothstep(far * 0.60, far * 0.98, dist));
    #else
        float density = (0.0011 + rainStrength * 0.0070) * FOG_DENSITY;
        return max(1.0 - exp(-dist * density), smoothstep(far * 0.62, far * 0.98, dist));
    #endif
}
#endif
