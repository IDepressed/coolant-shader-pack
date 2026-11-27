/*
    Coolant - shadow map helpers (Warm profile).
    Needs settings.glsl, common.glsl and shadow_settings.glsl.
*/

uniform mat4 shadowModelView;
uniform mat4 shadowProjection;

// Squeezes the shadow map toward the player so nearby shadows get more detail.
// The shadow pass and the lookup must use exactly the same function.
vec2 shadowDistortion(vec2 p) {
    float d = length(p) * COOLANT_SHADOW_DISTORT + (1.0 - COOLANT_SHADOW_DISTORT);
    return p / d;
}

#if defined FRAGMENT_SHADER && !defined SHADOW_PASS
uniform sampler2D shadowtex0;

// Sun/moon visibility from the shadow map.
// Returns x = visibility (0 = in shadow, 1 = lit), y = how much to trust it
// (1 inside the shadow distance, fading to 0 at its edge).
// offsetDir: view-space direction to push the lookup point off the surface (its normal, or the
// light direction for things without a normal, like particles) so surfaces don't shadow themselves.
// lightOffset: extra push toward the sun or moon, in blocks (used for leaves and plants, which
// are lit even where the sun only grazes them).
vec2 shadowLookup(vec3 viewPos, vec3 offsetDir, float lightOffset) {
    vec3 playerPos = (gbufferModelViewInverse * vec4(viewPos, 1.0)).xyz;
    vec4 sp = shadowProjection * (shadowModelView * vec4(playerPos, 1.0));
    vec3 lightDir = normalize(shadowLightPosition);
    float lightUp = max((mat3(gbufferModelViewInverse) * lightDir).y, 0.02);   // sine of the light's height

    // Fade out before the edge of the shadow map (measured from the player in light space)...
    float trust = 1.0 - smoothstep(0.75, 0.92, length(sp.xy));
    // ...and before the edge of the box Iris draws casters in (shadowDistance blocks from the player
    // along each world axis). When the sun is low, the caster of a shadow sits far toward the sun
    // from where the shadow lands, so the fade starts earlier (room for casters about 4 blocks up).
    float tanHeight = lightUp / sqrt(max(1.0 - lightUp * lightUp, 1e-4));
    float margin = clamp(4.0 / tanHeight, 2.0, 0.5 * shadowDistance);
    float worldDist = max(length(playerPos.xz), abs(playerPos.y));
    trust = min(trust, 1.0 - smoothstep(shadowDistance - margin - 8.0, shadowDistance - margin, worldDist));
    if (trust <= 0.0) return vec2(1.0, 0.0);

    // Push the point off the surface by about one shadow texel (texels grow away from you)
    float r = length(sp.xy);
    float scale = r * COOLANT_SHADOW_DISTORT + (1.0 - COOLANT_SHADOW_DISTORT);
    float texelBlocks = 2.0 * shadowDistance / float(shadowMapResolution) * scale * scale / (1.0 - COOLANT_SHADOW_DISTORT);
    float grazing = 1.0 - clamp(dot(offsetDir, lightDir), 0.0, 1.0);
    playerPos += mat3(gbufferModelViewInverse) * (offsetDir * (texelBlocks * (1.5 + 3.0 * grazing) + 0.02)
                                                  + lightDir * lightOffset);
    sp = shadowProjection * (shadowModelView * vec4(playerPos, 1.0));

    sp.xy = shadowDistortion(sp.xy);
    vec3 sc = sp.xyz * 0.5 + 0.5;

    float blocksPerDepth = 2.0 / abs(shadowProjection[2][2]);    // orthographic depth range in blocks
    float receiver = sc.z - 0.03 / blocksPerDepth;

    // 2x2 filtered lookup at texel centers (works whatever filtering Iris sets)
    float res = float(shadowMapResolution);
    vec2 t = sc.xy * res - 0.5;
    vec2 base = floor(t);
    vec2 f = t - base;
    vec2 uv = (base + 0.5) / res;
    float px = 1.0 / res;
    vec4 occ = vec4(texture2D(shadowtex0, uv).r,
                    texture2D(shadowtex0, uv + vec2(px, 0.0)).r,
                    texture2D(shadowtex0, uv + vec2(0.0, px)).r,
                    texture2D(shadowtex0, uv + vec2(px, px)).r);
    vec4 lit = step(receiver, occ);

    #if SHADOW_MAX_HEIGHT > 0
        // Height limit: ignore casters more than SHADOW_MAX_HEIGHT blocks above this surface.
        // (receiver - occ) is the distance along the light ray; times the light's upward
        // component, it's the vertical gap between the caster and this surface. Ignored casters
        // count as fully lit. (Falling back to the sky-light shading instead would leave a
        // hard-edged dark copy of the ignored shadow wherever sky light is low, like right under
        // a platform at noon.)
        vec4 gap = (receiver - occ) * (blocksPerDepth * lightUp);
        float limit = float(SHADOW_MAX_HEIGHT);
        lit = max(lit, smoothstep(limit - 0.5, limit + 1.0, gap));
    #endif

    float vis = mix(mix(lit.x, lit.y, f.x), mix(lit.z, lit.w, f.x), f.y);
    return vec2(vis, trust);
}
#endif
