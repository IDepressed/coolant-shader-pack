/*
    Coolant - untextured geometry: block selection outline, leads, debug lines.
*/

#include "/lib/settings.glsl"
#include "/lib/common.glsl"
#include "/lib/sky.glsl"
#include "/lib/lighting.glsl"
#include "/lib/fog.glsl"
#include "/lib/env.glsl"

varying vec4 glcolor;
varying vec2 lmcoord;
varying vec3 viewPos;

#ifdef VERTEX_SHADER
void main() {
    glcolor = gl_Color;
    lmcoord = (gl_TextureMatrix[1] * gl_MultiTexCoord1).xy;
    vec4 vpos = gl_ModelViewMatrix * gl_Vertex;
    viewPos = vpos.xyz;
    computeEnvironment(viewPos);
    gl_Position = gl_ProjectionMatrix * vpos;
}
#endif

#ifdef FRAGMENT_SHADER
/* DRAWBUFFERS:0 */
void main() {
    vec3 base = toLinear(glcolor.rgb);
    vec3 col = shadeSurface(base, vec3(0.0, 0.0, 1.0), false, lightmapCoord(lmcoord), 1.0, 0.0, viewPos, envSun, envAmbient, envNight);
    col = applyFog(col, viewPos, envFog);
    gl_FragData[0] = vec4(col, glcolor.a);
}
#endif
