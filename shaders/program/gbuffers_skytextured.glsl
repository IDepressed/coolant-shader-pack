/*
    Coolant - sun and moon textures.
    The sun is drawn by the deferred pass instead (round disc + glow), so only
    the moon texture (with its phases) is kept.
*/

#include "/lib/settings.glsl"
#include "/lib/common.glsl"
#include "/lib/sky.glsl"

varying vec2 texcoord;
varying vec4 glcolor;

#ifdef VERTEX_SHADER
void main() {
    texcoord = (gl_TextureMatrix[0] * gl_MultiTexCoord0).xy;
    glcolor = gl_Color;
    gl_Position = gl_ProjectionMatrix * (gl_ModelViewMatrix * gl_Vertex);
}
#endif

#ifdef FRAGMENT_SHADER
uniform sampler2D gtexture;
uniform int renderStage;

/* DRAWBUFFERS:0 */
void main() {
    #if !defined NETHER && !defined END && defined MC_RENDER_STAGE_MOON
        if (renderStage == MC_RENDER_STAGE_MOON) {
            vec4 c = texture2D(gtexture, texcoord) * glcolor;
            float daytime = dayFactor(sunElevation());
            gl_FragData[0] = vec4(toLinear(c.rgb) * 1.6 * mix(1.0, 0.35, daytime) * (1.0 - rainStrength), c.a);
            return;
        }
    #endif
    discard;
}
#endif
