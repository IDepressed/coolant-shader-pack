/*
    Coolant - final pass (full-screen pass #2 of 2).
    Bloom from cheap low-resolution mipmaps, exposure, filmic tone mapping,
    saturation, vignette, then conversion to screen colors.
*/

#include "/lib/settings.glsl"
#include "/lib/common.glsl"
#include "/lib/sky.glsl"

varying vec2 texcoord;

#ifdef VERTEX_SHADER
void main() {
    gl_Position = ftransform();
    texcoord = gl_MultiTexCoord0.xy;
}
#endif

#ifdef FRAGMENT_SHADER
uniform sampler2D colortex0;

/*
const int colortex0Format = R11F_G11F_B10F;
const vec4 colortex0ClearColor = vec4(0.0, 0.0, 0.0, 1.0);
*/

#ifdef BLOOM
const bool colortex0MipmapEnabled = true;
#endif

// Filmic curve (ACES fit by Krzysztof Narkowicz)
vec3 acesFilm(vec3 x) {
    return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}

void main() {
    vec3 color = texture2D(colortex0, texcoord).rgb;

    #ifdef BLOOM
        // Four symmetric taps per level. Warm samples only the three tighter levels.
        vec2 px = vec2(1.0 / viewWidth, 1.0 / viewHeight);
        vec3 bloom = vec3(0.0);
        float total = 0.0;
        #ifdef WARM_LOOK
        for (int i = 0; i < 3; i++) {
        #else
        for (int i = 0; i < 4; i++) {
        #endif
            float lod = 2.0 + float(i);
            vec2 o = px * exp2(lod) * 0.75;
            vec3 s = texture2D(colortex0, texcoord + vec2( o.x,  o.y), lod).rgb
                   + texture2D(colortex0, texcoord + vec2(-o.x,  o.y), lod).rgb
                   + texture2D(colortex0, texcoord + vec2( o.x, -o.y), lod).rgb
                   + texture2D(colortex0, texcoord + vec2(-o.x, -o.y), lod).rgb;
            float w = 1.0 + float(i) * 0.6;
            bloom += s * (0.25 * w);
            total += w;
        }
        bloom /= total;
        #ifdef WARM_LOOK
            // Keep the original scene sharp and let only bright neighborhoods contribute glow.
            float highlight = smoothstep(0.20, 0.80, luma(bloom));
            color += bloom * (0.16 * BLOOM_STRENGTH * highlight);
        #else
        color = mix(color, bloom, 0.10 * BLOOM_STRENGTH);
        #endif
    #endif

    // Exposure: brighter at night and underground, like your eyes adjusting
    #if defined NETHER
        float exposure = 1.5;
    #elif defined END
        float exposure = 1.6;
    #else
        float day = dayFactor(sunElevation());
        float exposure = mix(1.75, mix(1.9, 1.0, day), eyeSkyLight());
    #endif

    color = acesFilm(color * (exposure * EXPOSURE * 0.62));

    float l = luma(color);
    color = max(mix(vec3(l), color, SATURATION), 0.0);

    #ifdef VIGNETTE
        vec2 c = texcoord - 0.5;
        color *= 1.0 - dot(c, c) * 0.45;
    #endif

    color = pow(color, vec3(1.0 / 2.2));
    color += (hash12(gl_FragCoord.xy) - 0.5) / 255.0;    // dithering hides color banding
    gl_FragData[0] = vec4(color, 1.0);
}
#endif
