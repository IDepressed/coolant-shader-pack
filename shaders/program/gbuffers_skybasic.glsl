/*
    Coolant - vanilla sky geometry.
    The sky itself is painted later in the deferred pass, so here everything is
    written as black except the stars, which are kept and dimmed.
*/

#include "/lib/settings.glsl"
#include "/lib/common.glsl"

varying vec4 glcolor;

#ifdef VERTEX_SHADER
void main() {
    glcolor = gl_Color;
    gl_Position = gl_ProjectionMatrix * (gl_ModelViewMatrix * gl_Vertex);
}
#endif

#ifdef FRAGMENT_SHADER
uniform int renderStage;

/* DRAWBUFFERS:0 */
void main() {
    vec4 col = vec4(0.0, 0.0, 0.0, 1.0);
    #if !defined NETHER && !defined END && defined MC_RENDER_STAGE_STARS
        if (renderStage == MC_RENDER_STAGE_STARS) {
            col.rgb = glcolor.rgb * glcolor.a * (0.9 * STAR_BRIGHTNESS) * (1.0 - rainStrength);
        }
    #endif
    gl_FragData[0] = col;
}
#endif
