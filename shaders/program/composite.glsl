/*
    Coolant - composite pass: water reflects blocks (Warm profile only).
    Screen-space reflections: from each water pixel, a reflected ray steps across the screen
    through the depth buffer to find what it would hit. Pixels that aren't water exit early.
    Things off screen can't be reflected, so those keep the sky reflection.
*/

#include "/lib/settings.glsl"
#include "/lib/common.glsl"
#include "/lib/normals.glsl"

varying vec2 texcoord;

// ===================================================================== vertex
#ifdef VERTEX_SHADER
void main() {
    gl_Position = ftransform();
    texcoord = gl_MultiTexCoord0.xy;
}
#endif

// =================================================================== fragment
#ifdef FRAGMENT_SHADER

uniform sampler2D colortex0;
uniform sampler2D colortex1;
uniform sampler2D depthtex0;
uniform sampler2D depthtex1;
uniform float near;

/*
const int colortex1Format = RGBA16;
const bool colortex1Clear = true;
const vec4 colortex1ClearColor = vec4(0.0, 0.0, 0.0, 0.0);
*/

const int SSR_STEPS = 16;
const int SSR_REFINE = 4;
const float SSR_MAX_DISTANCE = 64.0;   // water farther than this keeps the plain sky reflection
const float SSR_RAY_LENGTH = 40.0;     // how far (in blocks) a reflection ray can travel

vec3 screenToView(vec2 uv, float depth) {
    vec4 p = gbufferProjectionInverse * vec4(vec3(uv, depth) * 2.0 - 1.0, 1.0);
    return p.xyz / p.w;
}

vec3 viewToScreen(vec3 v) {
    vec4 p = gbufferProjection * vec4(v, 1.0);
    return (p.xyz / p.w) * 0.5 + 0.5;
}

// View-space z (negative in front of the camera) of a depth buffer value
float viewZ(float depth) {
    return -gbufferProjection[3][2] / (depth * 2.0 - 1.0 + gbufferProjection[2][2]);
}

// Marches the reflected ray in even steps across the screen (so it can't jump over thin
// objects), interpolating depth correctly for perspective.
// rgb = reflected color, a = confidence (0 = nothing found on screen)
vec4 traceReflection(vec3 origin, vec3 dir) {
    float rayLength = SSR_RAY_LENGTH;
    if (dir.z > 0.0) rayLength = min(rayLength, (-near * 2.0 - origin.z) / dir.z);   // stay in front of the camera
    vec3 end = origin + dir * rayLength;

    vec2 s0 = viewToScreen(origin).xy;
    vec2 d = viewToScreen(end).xy - s0;

    // Only march the part of the ray that's on screen
    float tMax = 1.0;
    if (d.x > 0.0) tMax = min(tMax, (1.0 - s0.x) / d.x);
    if (d.x < 0.0) tMax = min(tMax, -s0.x / d.x);
    if (d.y > 0.0) tMax = min(tMax, (1.0 - s0.y) / d.y);
    if (d.y < 0.0) tMax = min(tMax, -s0.y / d.y);
    if (tMax <= 1e-5) return vec4(0.0);   // already at the screen edge

    float invZ0 = 1.0 / origin.z;
    float invZ1 = 1.0 / end.z;
    float prevT = 0.0;
#ifdef SSR_CLEANUP
    float prevRayZ = origin.z;
#endif
    for (int i = 1; i <= SSR_STEPS; i++) {
        float t = tMax * float(i) / float(SSR_STEPS);
        float rayZ = 1.0 / mix(invZ0, invZ1, t);
        float sceneZ = viewZ(texture2D(depthtex1, s0 + d * t).r);
        float behind = sceneZ - rayZ;   // > 0: ray went behind a surface
#ifdef SSR_CLEANUP
        float stepDepth = abs(rayZ - prevRayZ);
#else
        float stepDepth = abs(rayZ - 1.0 / mix(invZ0, invZ1, prevT));
#endif
        // depthtex1 includes your hand and held item (closer than 1 block); never reflect those
        if (behind > 0.0 && behind < stepDepth + 0.5 && sceneZ < -1.0) {
            // Narrow down where the ray crossed the surface
            float a = prevT;
            float b = t;
#ifdef SSR_CLEANUP
            float aZ = prevRayZ;
            float bZ = rayZ;
            float hitGap = behind;
#endif
            for (int j = 0; j < SSR_REFINE; j++) {
                float m = (a + b) * 0.5;
                float mz = 1.0 / mix(invZ0, invZ1, m);
#ifdef SSR_CLEANUP
                float midSceneZ = viewZ(texture2D(depthtex1, s0 + d * m).r);
                float midGap = midSceneZ - mz;
                if (midGap > 0.0 && midSceneZ < -1.0) {
                    b = m;
                    bZ = mz;
                    hitGap = midGap;
                } else {
                    a = m;
                    aZ = mz;
                }
#else
                if (viewZ(texture2D(depthtex1, s0 + d * m).r) - mz > 0.0) b = m;
                else a = m;
#endif
            }
            vec2 uv = s0 + d * b;
            vec2 edge = min(uv, 1.0 - uv);
            float fade = smoothstep(0.0, 0.07, min(edge.x, edge.y)) * (1.0 - 0.6 * b / tMax);
#ifdef SSR_CLEANUP
            // A crossing should fit in the final depth interval, with room for depth quantization.
            // Fade larger gaps back to the sky reflection to hide smears at silhouettes.
            float tolerance = abs(bZ - aZ) + 0.05;
            fade *= 1.0 - smoothstep(tolerance, tolerance + 0.25, hitGap);
#endif
            return vec4(texture2D(colortex0, uv).rgb, fade);
        }
        prevT = t;
#ifdef SSR_CLEANUP
        prevRayZ = rayZ;
#endif
    }
    return vec4(0.0);
}

/* DRAWBUFFERS:0 */
void main() {
    vec3 color = texture2D(colortex0, texcoord).rgb;
    vec4 water = texture2D(colortex1, texcoord);

    // water.g = how strongly this pixel reflects (Fresnel, minus fog); 0 for everything but water
    if (water.g > 0.004 && isEyeInWater == 0) {
        vec3 viewPos = screenToView(texcoord, texture2D(depthtex0, texcoord).r);
        float dist = length(viewPos);
        // Particles, rain and see-through held items are drawn after the water without updating
        // colortex1, but they write depth (rain because shaders.properties sets rain.depth with
        // Block Reflections on). Only reflect where the water is still the closest surface.
        bool waterOnTop = abs(water.b * WATER_KEY_RANGE - dist) < 0.05 + dist * 0.002;
        if (dist < SSR_MAX_DISTANCE && waterOnTop) {
            // On top surfaces, reflections use calmer waves than the ripples, so reflected blocks stay
            // readable. The sides of flowing water and waterfalls keep their own normal.
            vec3 waveN = decodeNormal(unpack2x8(water.r));
            vec3 n = dot(waveN, upDir()) > 0.5 ? normalize(mix(upDir(), waveN, 0.5)) : waveN;
            vec3 R = reflect(viewPos / dist, n);
            vec4 hit = traceReflection(viewPos + n * 0.05, R);
            // A little stronger than physically correct, so reflected blocks are easy to see
            float weight = hit.a * min(water.g * 1.6, 1.0) * (1.0 - smoothstep(SSR_MAX_DISTANCE * 0.75, SSR_MAX_DISTANCE, dist));
            color = mix(color, hit.rgb, weight);
        }
    }

    gl_FragData[0] = vec4(color, 1.0);
}

#endif
