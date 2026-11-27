/*
    Coolant - deferred pass (full-screen pass #1 of 2).
    Runs after solid blocks and before water/glass. Paints the sky, sun, clouds
    and stars into every pixel that has no geometry; everything else passes through.
*/

#include "/lib/settings.glsl"
#include "/lib/common.glsl"
#include "/lib/sky.glsl"
#include "/lib/fog.glsl"

varying vec2 texcoord;

#ifdef VERTEX_SHADER
void main() {
    gl_Position = ftransform();
    texcoord = gl_MultiTexCoord0.xy;
}
#endif

#ifdef FRAGMENT_SHADER
uniform sampler2D colortex0;
uniform sampler2D depthtex0;

/*
const int colortex0Format = R11F_G11F_B10F;
const vec4 colortex0ClearColor = vec4(0.0, 0.0, 0.0, 1.0);
*/

/* DRAWBUFFERS:0 */
void main() {
    vec3 color = texture2D(colortex0, texcoord).rgb;
    float depth = texture2D(depthtex0, texcoord).r;

    if (depth >= 1.0) {
        // Direction of this pixel's view ray (near plane point, always finite)
        vec4 vp = gbufferProjectionInverse * vec4(texcoord * 2.0 - 1.0, -1.0, 1.0);
        vec3 dir = normalize(vp.xyz / vp.w);

        #if defined NETHER
            color = toLinear(fogColor) * 0.55;
        #elif defined END
            color = endSky(dir);
        #else
            if (isEyeInWater == 1) {
                color = waterFogColor();
            } else {
                // color already holds the moon and stars drawn earlier on black
                vec3 sky = skyColor(dir, true) + color;
                #ifdef CLOUDS
                    vec4 cl = cloudLayer(dir, directLightColor(), ambientColor());
                    sky = mix(sky, cl.rgb, cl.a);
                #endif
                color = sky;
            }
        #endif

        if (isEyeInWater == 2) color = vec3(1.0, 0.30, 0.04) * 1.5;
        if (isEyeInWater == 3) color = vec3(0.62, 0.70, 0.80);
        color *= 1.0 - max(blindness, darknessFactor);
    }

    gl_FragData[0] = vec4(color, 1.0);
}
#endif
