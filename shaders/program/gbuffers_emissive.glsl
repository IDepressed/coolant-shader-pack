/*
    Coolant - things that make their own light:
    beacon beams, glowing mob eyes, enchantment glint, lightning bolts.
*/

#include "/lib/settings.glsl"
#include "/lib/common.glsl"
#include "/lib/sky.glsl"
#include "/lib/fog.glsl"
#include "/lib/env.glsl"

varying vec2 texcoord;
varying vec4 glcolor;
varying vec3 viewPos;

#ifdef VERTEX_SHADER
void main() {
    texcoord = (gl_TextureMatrix[0] * gl_MultiTexCoord0).xy;
    glcolor = gl_Color;
    vec4 vpos = gl_ModelViewMatrix * gl_Vertex;
    viewPos = vpos.xyz;
    computeEnvironment(viewPos);
    gl_Position = gl_ProjectionMatrix * vpos;
}
#endif

#ifdef FRAGMENT_SHADER
uniform sampler2D gtexture;

/* DRAWBUFFERS:0 */
void main() {
    #ifdef PROGRAM_LIGHTNING
        vec4 c = glcolor;
    #else
        vec4 c = texture2D(gtexture, texcoord) * glcolor;
    #endif
    vec3 col = toLinear(c.rgb);

    #if defined PROGRAM_BEACON
        col *= 2.5 * EMISSIVE_STRENGTH;
        col = applyFog(col, viewPos, envFog);       // beams are blended normally, so regular fog works
    #elif defined PROGRAM_SPIDEREYES
        col *= 1.8 * EMISSIVE_STRENGTH;     // added on top of the mob, so no fog color mixing
    #elif defined PROGRAM_LIGHTNING
        col *= 6.0;
    #else
        col *= 0.9;                         // enchantment glint
    #endif

    gl_FragData[0] = vec4(col, c.a);
}
#endif
