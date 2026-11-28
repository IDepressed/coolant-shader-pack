/*
    Coolant - time of day, light colors, sky, clouds and stars.
    Everything here is plain math on directions: no extra render passes, no textures.
*/

// Sun height above the horizon: 1 = straight up, 0 = on the horizon, negative = below
float sunElevation() {
    return dot(normalize(sunPosition), upDir());
}

// 0 at night, 1 in full daylight
float dayFactor(float sunElev) {
    return smoothstep(-0.10, 0.20, sunElev);
}

// Peaks around sunrise and sunset
float twilightFactor(float sunElev) {
    return smoothstep(-0.30, -0.02, sunElev) * (1.0 - smoothstep(0.0, 0.35, sunElev));
}

vec3 sunlightColor(float sunElev) {
    vec3 noon = vec3(1.00, 0.93, 0.82);
    #ifdef WARM_LOOK
        vec3 low = vec3(0.94, 0.56, 0.23);
    #else
        vec3 low = vec3(1.00, 0.48, 0.18);
    #endif
    vec3 c = mix(low, noon, smoothstep(0.02, 0.45, sunElev));
    return c * smoothstep(-0.04, 0.10, sunElev) * 3.0;
}

vec3 moonlightColor(float moonElev) {
    float fullness = abs(float(moonPhase) - 4.0) / 4.0;   // 1 = full moon, 0 = new moon
    float brightness = 0.35 + 0.65 * fullness;
    return vec3(0.42, 0.56, 1.00) * 0.18 * brightness * smoothstep(-0.04, 0.10, moonElev);
}

// Direct light from whichever of the sun or moon is currently up
vec3 directLightColorFrom(vec3 up, vec3 sunDir) {
    vec3 L = normalize(shadowLightPosition);
    float lightElev = dot(L, up);
    vec3 c;
    if (dot(L, sunDir) > 0.0) {
        c = sunlightColor(lightElev);
    } else {
        c = moonlightColor(lightElev);
    }
    // Fade out right at the horizon so the sun/moon hand-over doesn't pop
    c *= smoothstep(0.0, 0.07, lightElev);
    return c * (1.0 - rainStrength * 0.85) * SUN_STRENGTH;
}

vec3 directLightColor() {
    return directLightColorFrom(upDir(), normalize(sunPosition));
}

// Soft light coming from the whole sky
vec3 ambientColorFrom(float sunElev) {
    float day = smoothstep(-0.12, 0.25, sunElev);
    float twi = twilightFactor(sunElev);
    vec3 dayAmb = vec3(0.60, 0.73, 1.00) * 1.05;
    vec3 nightAmb = vec3(0.20, 0.26, 0.42) * 0.07;
    #ifdef WARM_LOOK
        vec3 twiAmb = vec3(0.52, 0.45, 0.59) * 0.30;
    #else
        vec3 twiAmb = vec3(0.62, 0.44, 0.46) * 0.30;
    #endif
    vec3 a = mix(nightAmb, dayAmb, day) + twiAmb * twi;
    a = mix(a, vec3(luma(a)) * 0.80, rainStrength * 0.70);
    return a * AMBIENT_STRENGTH;
}

vec3 ambientColor() {
    return ambientColorFrom(sunElevation());
}

// Overworld sky color for a view-space direction.
// up/sunDir/sunElev are passed in so callers can share them. withSun adds the sun disc,
// withMoon the faint glow around the moon.
vec3 skyColorFrom(vec3 dir, vec3 up, vec3 sunDir, float sunElev, bool withSun, bool withMoon) {
    float elev = dot(dir, up);
    float day = dayFactor(sunElev);
    float twi = twilightFactor(sunElev);

    // How much this direction faces the sun around the horizon (0 = away, 1 = towards)
    vec3 dirFlat = dir - up * elev;
    vec3 sunFlat = sunDir - up * sunElev;
    float facing = dot(dirFlat, sunFlat) * inversesqrt(max(dot(dirFlat, dirFlat) * dot(sunFlat, sunFlat), 1e-8));
    facing = facing * 0.5 + 0.5;

    vec3 zenith = mix(vec3(0.0030, 0.0055, 0.0140), vec3(0.10, 0.24, 0.78), day);
    vec3 horizon = mix(vec3(0.0100, 0.0160, 0.0320), vec3(0.48, 0.66, 1.00), day);
    #ifdef WARM_LOOK
        vec3 twiHorizon = mix(vec3(0.26, 0.22, 0.38), vec3(0.86, 0.48, 0.26), facing * facing);
    #else
        vec3 twiHorizon = mix(vec3(0.28, 0.18, 0.40), vec3(1.10, 0.42, 0.12), facing * facing);
    #endif
    horizon = mix(horizon, twiHorizon, twi);
    #ifdef WARM_LOOK
        zenith = mix(zenith, vec3(0.14, 0.16, 0.31), twi * 0.55);
    #else
        zenith = mix(zenith, vec3(0.12, 0.14, 0.34), twi * 0.55);
    #endif

    float h = 1.0 - clamp(elev, 0.0, 1.0);
    h *= h;
    h *= h;
    vec3 sky = mix(zenith, horizon, h);
    // Below the horizon, fade a little darker so distant fog doesn't glow
    sky *= 1.0 - 0.55 * smoothstep(0.0, -0.45, elev);

    // Glow around the sun, strongest at sunrise and sunset
    float cs = clamp(dot(dir, sunDir), 0.0, 1.0);
    #ifdef WARM_LOOK
        vec3 glowCol = mix(vec3(0.98, 0.60, 0.30), vec3(1.00, 0.86, 0.66), smoothstep(0.0, 0.45, sunElev));
    #else
        vec3 glowCol = mix(vec3(1.00, 0.50, 0.18), vec3(1.00, 0.86, 0.66), smoothstep(0.0, 0.45, sunElev));
    #endif
    float glow = pow(cs, 5.0) * 0.22 + pow(cs, 48.0) * 0.85;
    sky += glowCol * glow * (day * 0.35 + twi * 1.30) * (1.0 - rainStrength * 0.8);

    // Faint glow around the moon
    if (withMoon) {
        float cm = clamp(dot(dir, normalize(moonPosition)), 0.0, 1.0);
        sky += vec3(0.20, 0.30, 0.55) * pow(cm, 24.0) * 0.05 * (1.0 - day) * (1.0 - rainStrength);
    }

    // Overcast skies
    sky = mix(sky, vec3(luma(sky)) * vec3(0.92, 0.97, 1.05) * 0.70, rainStrength * 0.85);

    if (withSun) {
        float disc = smoothstep(0.99910, 0.99940, cs);
        #ifdef WARM_LOOK
            vec3 discCol = mix(vec3(0.98, 0.58, 0.25), vec3(1.0, 0.95, 0.88), smoothstep(0.0, 0.3, sunElev));
        #else
            vec3 discCol = mix(vec3(1.0, 0.45, 0.15), vec3(1.0, 0.95, 0.88), smoothstep(0.0, 0.3, sunElev));
        #endif
        sky += discCol * disc * 40.0 * (1.0 - rainStrength) * smoothstep(-0.03, 0.01, elev);
    }
    return sky;
}

vec3 skyColor(vec3 dir, bool withSun) {
    vec3 sunDir = normalize(sunPosition);
    vec3 up = upDir();
    return skyColorFrom(dir, up, sunDir, dot(sunDir, up), withSun, true);
}

#ifdef CLOUDS
// One flat, soft cloud layer. Returns rgb = cloud color, a = coverage. dir is view-space.
vec4 cloudLayer(vec3 dir, vec3 light, vec3 amb) {
    vec3 dirW = mat3(gbufferModelViewInverse) * dir;
    if (dirW.y < 0.01) return vec4(0.0);
    float height = 260.0 - cameraPosition.y;
    if (height < 20.0) return vec4(0.0);    // flying above the clouds: skip them

    float t = height / dirW.y;
    vec2 p = cameraPosition.xz + dirW.xz * t;
    p += vec2(frameTimeCounter * 3.0, frameTimeCounter * 1.0);   // wind
    p *= 0.0022;
    float n = valueNoise(p) * 0.55
            + valueNoise(p * 2.7 + 13.1) * 0.30
            + valueNoise(p * 7.3 + 41.7) * 0.15;

    float threshold = 0.63 - 0.10 * CLOUD_AMOUNT - 0.22 * rainStrength;
    float density = smoothstep(threshold, threshold + 0.18, n);
    float fade = smoothstep(0.02, 0.20, dirW.y);   // thin out toward the horizon

    float cs = clamp(dot(dir, normalize(shadowLightPosition)), 0.0, 1.0);
    vec3 bright = light * (0.30 + 0.70 * pow(cs, 4.0)) * 0.45 + amb * 1.10;
    vec3 dark = amb * 0.65 + light * 0.06;
    vec3 col = mix(bright, dark, density * 0.55);
    col = mix(col, vec3(luma(col)) * 0.90, rainStrength * 0.60);

    return vec4(col, density * fade);
}
#endif

// Procedural star field (used for the End sky). dirW is a world-space direction.
float starField(vec3 dirW) {
    vec3 p = dirW * 220.0;
    vec3 cell = floor(p);
    float h = hash13(cell);
    if (h < 0.985) return 0.0;
    vec3 starPos = cell + hash33(cell);
    float d = length(p - starPos);
    return smoothstep(0.55, 0.0, d) * (h - 0.985) / 0.015;
}

vec3 endSky(vec3 dir) {
    vec3 dirW = normalize(mat3(gbufferModelViewInverse) * dir);
    vec3 c = mix(vec3(0.016, 0.010, 0.024), vec3(0.050, 0.028, 0.075), smoothstep(-0.3, 0.7, dirW.y));
    float neb = valueNoise(dirW.xz / (abs(dirW.y) + 0.6) * 3.0 + 7.0);
    c += vec3(0.05, 0.02, 0.07) * neb * neb;
    c += vec3(0.85, 0.80, 1.00) * starField(dirW) * 0.9 * STAR_BRIGHTNESS;
    return c;
}
