/*
    Coolant - how gbuffers_water hands water to the composite pass (Warm, Block Reflections).
    colortex1 is RGBA16:
      r = water normal (octahedral encoding, 8 + 8 bits packed into one channel)
      g = how strongly the water reflects (0 for everything but water)
      b = distance from the camera / WATER_KEY_RANGE, so composite can check that the water
          is still the closest thing at that pixel
      a = 1, so translucent blending overwrites instead of mixing
*/

const float WATER_KEY_RANGE = 64.0;   // blocks; must be at least SSR_MAX_DISTANCE in composite.glsl

vec2 signNotZero(vec2 v) {
    return vec2(v.x >= 0.0 ? 1.0 : -1.0, v.y >= 0.0 ? 1.0 : -1.0);
}

vec2 encodeNormal(vec3 n) {
    n /= abs(n.x) + abs(n.y) + abs(n.z);
    vec2 e = n.z >= 0.0 ? n.xy : (1.0 - abs(n.yx)) * signNotZero(n.xy);
    return e * 0.5 + 0.5;
}

vec3 decodeNormal(vec2 e) {
    e = e * 2.0 - 1.0;
    vec3 n = vec3(e, 1.0 - abs(e.x) - abs(e.y));
    if (n.z < 0.0) n.xy = (1.0 - abs(n.yx)) * signNotZero(n.xy);
    return normalize(n);
}

// Two 0..1 values at 8 bits each, packed into one 16-bit channel and back
float pack2x8(vec2 v) {
    vec2 q = floor(clamp(v, 0.0, 1.0) * 255.0 + 0.5);
    return (q.x * 256.0 + q.y) / 65535.0;
}

vec2 unpack2x8(float p) {
    float v = floor(p * 65535.0 + 0.5);
    float hi = floor(v / 256.0);
    return vec2(hi, v - hi * 256.0) / 255.0;
}
