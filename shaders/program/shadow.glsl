/*
    Coolant - shadow pass (Warm profile only).
    Draws the world from the sun's (or moon's) point of view into the shadow map.
    Only terrain within shadowDistance is drawn, which is what keeps this affordable.
*/

#include "/lib/settings.glsl"
#include "/lib/common.glsl"
#include "/lib/shadow_settings.glsl"
#include "/lib/shadows.glsl"

varying vec2 texcoord;

// ===================================================================== vertex
#ifdef VERTEX_SHADER

attribute vec4 mc_Entity;
attribute vec4 mc_midTexCoord;
uniform mat4 shadowModelViewInverse;

// Must match windOffset() in gbuffers_lit.glsl exactly, or swaying plants and their
// shadows drift apart.
vec3 windOffset(vec3 worldPos, float amount) {
    float t = frameTimeCounter * WAVING_SPEED;
    float a = sin(t * 1.9 + worldPos.x * 0.55 + worldPos.z * 0.35)
            + sin(t * 3.1 + worldPos.x * 1.27 - worldPos.z * 0.83) * 0.45;
    float b = sin(t * 1.6 + worldPos.z * 0.61 - worldPos.x * 0.27)
            + sin(t * 2.7 - worldPos.z * 1.11 + worldPos.x * 0.73) * 0.45;
    return vec3(a, 0.0, b) * (amount * 0.045 * (1.0 + rainStrength * 1.2));
}

void main() {
    #ifdef SHADOW_ENTITIES
        // Mob shadows are switched on in shaders.properties (shadowEntities); nothing to do here.
    #endif
    texcoord = (gl_TextureMatrix[0] * gl_MultiTexCoord0).xy;
    float id = mc_Entity.x;

    // Water and nether portals don't cast shadows: push them out of view
    if (abs(id - 10001.0) < 0.5 || abs(id - 10008.0) < 0.5) {
        gl_Position = vec4(10.0, 10.0, 10.0, 1.0);
        return;
    }

    vec4 vpos = gl_ModelViewMatrix * gl_Vertex;

    float amount = 0.0;
    bool topVertex = gl_MultiTexCoord0.t < mc_midTexCoord.t;
    #ifdef WAVING_LEAVES
        if (abs(id - 10002.0) < 0.5) amount = 0.55;
    #endif
    #ifdef WAVING_PLANTS
        if (abs(id - 10003.0) < 0.5 && topVertex) amount = 1.0;
        if (abs(id - 10004.0) < 0.5 && topVertex) amount = 1.0;
        if (abs(id - 10005.0) < 0.5) amount = topVertex ? 2.0 : 1.0;
    #endif
    if (amount > 0.0) {
        vec3 worldPos = (shadowModelViewInverse * vpos).xyz + cameraPosition;
        worldPos += windOffset(worldPos, amount);
        vpos = shadowModelView * vec4(worldPos - cameraPosition, 1.0);
    }

    gl_Position = gl_ProjectionMatrix * vpos;
    gl_Position.xy = shadowDistortion(gl_Position.xy);
}

#endif

// =================================================================== fragment
#ifdef FRAGMENT_SHADER

uniform sampler2D gtexture;

// Only the shadow depth is used. Iris still needs one color target for this pass, so it gets the
// smallest format and is never cleared. (Without a DRAWBUFFERS line, Iris would attach two
// full-size RGBA8 color targets to the shadow pass and clear them every frame.)
/*
const int shadowcolor0Format = R8;
const bool shadowcolor0Clear = false;
*/

/* DRAWBUFFERS:0 */

void main() {
    // Only depth matters. Cut-out textures (leaves, grass) must not cast square shadows.
    // Iris adds the alpha test from this output's alpha: 0.5 for cutout terrain (leaves, like the
    // main pass), 0.1 for entities, none for solid terrain, which keeps early depth testing.
    gl_FragData[0] = vec4(1.0, 1.0, 1.0, texture2D(gtexture, texcoord).a);
}

#endif
