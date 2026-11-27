/*
    Coolant - see-through blocks: water, stained glass, ice, slime, honey, nether portals.
*/

#include "/lib/settings.glsl"
#include "/lib/common.glsl"
#include "/lib/sky.glsl"
#include "/lib/lighting.glsl"
#include "/lib/fog.glsl"
#include "/lib/water.glsl"
#include "/lib/env.glsl"
// Block reflections hand water info to the composite pass. There's no water in the Nether,
// so the Nether has no reflection pass and nothing is written there.
#if defined WATER_SSR && !defined NETHER
#include "/lib/normals.glsl"
#endif

varying vec2 texcoord;
varying vec2 lmcoord;
varying vec4 glcolor;
varying vec3 viewPos;
varying vec3 normal;
varying float materialId;

// ===================================================================== vertex
#ifdef VERTEX_SHADER

attribute vec4 mc_Entity;

void main() {
    texcoord = (gl_TextureMatrix[0] * gl_MultiTexCoord0).xy;
    lmcoord = (gl_TextureMatrix[1] * gl_MultiTexCoord1).xy;
    glcolor = gl_Color;
    normal = normalize(gl_NormalMatrix * gl_Normal);
    materialId = mc_Entity.x;

    vec4 vpos = gl_ModelViewMatrix * gl_Vertex;
    viewPos = vpos.xyz;
    computeEnvironment(viewPos);
    gl_Position = gl_ProjectionMatrix * vpos;
}

#endif

// =================================================================== fragment
#ifdef FRAGMENT_SHADER

uniform sampler2D gtexture;

#if defined WATER_SSR && !defined NETHER
/* DRAWBUFFERS:01 */
#else
/* DRAWBUFFERS:0 */
#endif

void main() {
    vec4 tex = texture2D(gtexture, texcoord);
    vec2 lm = lightmapCoord(lmcoord);
    vec3 n = normalize(normal);
    vec4 result;

    if (abs(materialId - 10001.0) < 0.5) {
        // Water: the vertex color carries the biome's water color
        result = shadeWater(viewPos, n, lm, toLinear(glcolor.rgb), luma(tex.rgb), envSun, envAmbient);
    } else {
        // separateAo=true: vertex alpha is ambient occlusion, texture alpha is transparency
        vec3 base = toLinear(tex.rgb * glcolor.rgb);
        vec3 col = shadeSurface(base, n, true, lm, glcolor.a, 0.0, viewPos, envSun, envAmbient, envNight);
        // Glowing see-through blocks: nether portals, and lava in case it's drawn here
        if (abs(materialId - 10008.0) < 0.5) col = base * (3.0 * EMISSIVE_STRENGTH);
        if (abs(materialId - 10006.0) < 0.5) col = base * (3.2 * EMISSIVE_STRENGTH);
        result = vec4(col, tex.a);
    }

    result.rgb = applyFog(result.rgb, viewPos, envFog);
    gl_FragData[0] = result;

    #if defined WATER_SSR && !defined NETHER
        // For the composite pass (layout in lib/normals.glsl): the water's normal, how strongly it
        // reflects (0 = not water) and its distance
        float reflectWeight = 0.0;
        if (abs(materialId - 10001.0) < 0.5) reflectWeight = gWaterFresnel * (1.0 - fogAmount(length(viewPos)));
        gl_FragData[1] = vec4(pack2x8(encodeNormal(gWaterNormal)), reflectWeight,
                              clamp(length(viewPos) / WATER_KEY_RANGE, 0.0, 1.0), 1.0);
    #endif
}

#endif
