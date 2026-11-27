/*
    Coolant - lit geometry.
    Used for terrain, block entities (chests, signs...), mobs and players,
    the held item/hand, particles, rain/snow and (if ever forced on) vanilla clouds.
    Lighting and fog are done right here, in one pass ("forward" shading).
*/

#include "/lib/settings.glsl"
#include "/lib/common.glsl"
#include "/lib/sky.glsl"
#include "/lib/lighting.glsl"
#include "/lib/fog.glsl"
#include "/lib/env.glsl"

#if defined PROGRAM_PARTICLES || defined PROGRAM_WEATHER || defined PROGRAM_CLOUDS
    #define NO_NORMALS
#endif

varying vec2 texcoord;
varying vec2 lmcoord;
varying vec4 glcolor;
varying vec3 viewPos;
varying vec3 normal;
varying float materialId;

// ===================================================================== vertex
#ifdef VERTEX_SHADER

#ifdef PROGRAM_TERRAIN
attribute vec4 mc_Entity;
attribute vec4 mc_midTexCoord;

vec3 windOffset(vec3 worldPos, float amount) {
    float t = frameTimeCounter * WAVING_SPEED;
    float a = sin(t * 1.9 + worldPos.x * 0.55 + worldPos.z * 0.35)
            + sin(t * 3.1 + worldPos.x * 1.27 - worldPos.z * 0.83) * 0.45;
    float b = sin(t * 1.6 + worldPos.z * 0.61 - worldPos.x * 0.27)
            + sin(t * 2.7 - worldPos.z * 1.11 + worldPos.x * 0.73) * 0.45;
    return vec3(a, 0.0, b) * (amount * 0.045 * (1.0 + rainStrength * 1.2));
}
#endif

void main() {
    texcoord = (gl_TextureMatrix[0] * gl_MultiTexCoord0).xy;
    lmcoord = (gl_TextureMatrix[1] * gl_MultiTexCoord1).xy;
    glcolor = gl_Color;
    materialId = 0.0;

    #ifdef NO_NORMALS
        normal = vec3(0.0, 0.0, 1.0);
    #else
        normal = normalize(gl_NormalMatrix * gl_Normal);
    #endif

    vec4 vpos = gl_ModelViewMatrix * gl_Vertex;

    #ifdef PROGRAM_TERRAIN
        materialId = mc_Entity.x;
        float amount = 0.0;
        bool topVertex = gl_MultiTexCoord0.t < mc_midTexCoord.t;
        #ifdef WAVING_LEAVES
            if (abs(materialId - 10002.0) < 0.5) amount = 0.55;
        #endif
        #ifdef WAVING_PLANTS
            if (abs(materialId - 10003.0) < 0.5 && topVertex) amount = 1.0;   // small plants: top only
            if (abs(materialId - 10004.0) < 0.5 && topVertex) amount = 1.0;   // tall plant, lower half
            if (abs(materialId - 10005.0) < 0.5) amount = topVertex ? 2.0 : 1.0; // tall plant, upper half
        #endif
        if (amount > 0.0) {
            vec3 worldPos = (gbufferModelViewInverse * vpos).xyz + cameraPosition;
            worldPos += windOffset(worldPos, amount);
            vpos = gbufferModelView * vec4(worldPos - cameraPosition, 1.0);
        }
    #endif

    viewPos = vpos.xyz;
    computeEnvironment(viewPos);
    gl_Position = gl_ProjectionMatrix * vpos;
}

#endif

// =================================================================== fragment
#ifdef FRAGMENT_SHADER

uniform sampler2D gtexture;
#ifdef PROGRAM_ENTITIES
uniform vec4 entityColor;
#endif

/* DRAWBUFFERS:0 */

void main() {
    vec4 tex = texture2D(gtexture, texcoord);
    vec2 lm = lightmapCoord(lmcoord);
    float ao = 1.0;
    vec4 albedo;

    #ifdef PROGRAM_TERRAIN
        // separateAo=true: vertex alpha carries ambient occlusion for terrain
        albedo = vec4(tex.rgb * glcolor.rgb, tex.a);
        ao = glcolor.a;
    #else
        albedo = tex * glcolor;
    #endif

    #ifdef PROGRAM_ENTITIES
        albedo.rgb = mix(albedo.rgb, entityColor.rgb, entityColor.a);    // hurt / creeper flash
    #endif

    vec3 base = toLinear(albedo.rgb);
    float foliage = 0.0;
    float emission = 0.0;

    #ifdef PROGRAM_TERRAIN
        if (materialId > 10001.5 && materialId < 10005.5) foliage = 1.0;
        if (abs(materialId - 10006.0) < 0.5) emission = 1.0;          // glows all over
        if (abs(materialId - 10007.0) < 0.5) {                        // only bright parts glow
            emission = smoothstep(0.55, 0.85, max(albedo.r, max(albedo.g, albedo.b)));
        }
        // Wet surfaces get a bit darker in the rain
        base *= 1.0 - 0.18 * wetness * smoothstep(0.85, 0.97, lm.y);
    #endif

    #ifdef NO_NORMALS
        vec3 col = shadeSurface(base, vec3(0.0, 0.0, 1.0), false, lm, ao, foliage, viewPos, envSun, envAmbient, envNight);
    #else
        vec3 col = shadeSurface(base, normalize(normal), true, lm, ao, foliage, viewPos, envSun, envAmbient, envNight);
    #endif

    col = mix(col, base * (3.2 * EMISSIVE_STRENGTH), emission);

    #ifdef PROGRAM_WEATHER
        albedo.a *= 0.55;
    #endif

    col = applyFog(col, viewPos, envFog);
    gl_FragData[0] = vec4(col, albedo.a);
}

#endif
