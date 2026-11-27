/*
    Coolant - water surface.
    Waves are a sum of five sine waves (pure math). Reflections show the sky
    and clouds computed directly; there are no screen-space reflections.
*/

#ifdef WATER_SSR
// Read by gbuffers_water to tell the composite pass where and how strongly to add block reflections
vec3 gWaterNormal = vec3(0.0, 0.0, 1.0);
float gWaterFresnel = 0.0;
#endif

vec2 waveTerm(vec2 p, float t, vec2 d, float wavelength, float amplitude, float speed) {
    float k = 6.2831853 / wavelength;
    return d * (amplitude * k * cos(k * dot(d, p) + t * speed));
}

// Slope (height gradient) of the water surface at world position p
vec2 waveSlope(vec2 p, float t) {
    vec2 g = waveTerm(p, t, vec2( 0.894,  0.447), 8.0, 0.060, 1.10);
    g += waveTerm(p, t, vec2(-0.555,  0.832), 4.9, 0.040, 1.45);
    g += waveTerm(p, t, vec2( 0.243, -0.970), 3.0, 0.026, 1.90);
    g += waveTerm(p, t, vec2(-0.928, -0.371), 1.8, 0.014, 2.40);
    g += waveTerm(p, t, vec2( 0.625,  0.781), 1.1, 0.008, 3.10);
    return g;
}

// Returns rgb color and alpha for a water surface fragment
vec4 shadeWater(vec3 viewPos, vec3 normal, vec2 lm, vec3 waterTint, float texLuma, vec3 sunLight, vec3 skyAmbient) {
    vec3 up = upDir();
    vec3 V = normalize(viewPos);
    vec3 n = normal;

    #ifdef WATER_WAVES
        if (dot(normal, up) > 0.5) {
            vec3 worldPos = (gbufferModelViewInverse * vec4(viewPos, 1.0)).xyz + cameraPosition;
            vec2 s = waveSlope(worldPos.xz, frameTimeCounter) * WAVE_STRENGTH;
            s /= 1.0 + length(viewPos) * 0.04;     // calmer in the distance, avoids shimmering
            vec3 nW = normalize(vec3(-s.x, 1.0, -s.y));
            n = normalize(mat3(gbufferModelView) * nW);
        }
    #endif

    vec3 bodyLight = sceneLighting(n, true, lm, 1.0, 0.0, viewPos, sunLight, skyAmbient);
    vec3 body = waterTint * (0.14 + 0.16 * texLuma) * bodyLight;

    if (isEyeInWater == 1) {
        // Seen from underwater
        return vec4(mix(body, waterFogColor(), 0.5), 0.55);
    }

    float cosT = clamp(dot(-V, n), 0.0, 1.0);
    float F = 0.02 + 0.98 * pow(1.0 - cosT, 5.0);     // Fresnel: more reflective at shallow angles
    #ifdef WATER_SSR
        gWaterNormal = n;
        gWaterFresnel = F;
    #endif

    #if defined NETHER || defined END
        vec3 refl = body * 0.5;
    #else
        vec3 R = reflect(V, n);
        vec3 refl = skyColor(R, false);
        #ifdef CLOUDS
        #ifdef WATER_CLOUD_REFLECTIONS
            vec4 cl = cloudLayer(R, sunLight, skyAmbient);
            refl = mix(refl, cl.rgb, cl.a);
        #endif
        #endif

        // Sun or moon glint
        vec3 L = normalize(shadowLightPosition);
        vec3 H = normalize(L - V);
        float spec = pow(clamp(dot(n, H), 0.0, 1.0), 380.0) * 26.0;
        #ifdef SHADOWS
            refl += sunLight * spec * gDirectVisibility;
        #else
        refl += sunLight * spec * smoothstep(0.80, 0.965, lm.y);
        #endif

        // No sky to reflect under a roof or in a cave
        refl = mix(bodyLight * 0.04, refl, lm.y * lm.y * lm.y);
    #endif

    float a0 = WATER_OPACITY;
    float alpha = 1.0 - (1.0 - a0) * (1.0 - F);
    vec3 col = (body * a0 * (1.0 - F) + refl * F) / max(alpha, 0.001);
    return vec4(col, alpha);
}
