/*
    Coolant - block-breaking cracks. This overlay is multiplied onto the block,
    so the texture is passed through untouched.
*/

#include "/lib/settings.glsl"
#include "/lib/common.glsl"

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

/* DRAWBUFFERS:0 */
void main() {
    gl_FragData[0] = texture2D(gtexture, texcoord) * glcolor;
}
#endif
