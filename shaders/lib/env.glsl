/*
    Coolant - frame-wide light and fog colors.
    These only change with the time of day and weather, so they are computed once per
    vertex and handed to the pixel shader, instead of being recomputed for every pixel.
*/

varying vec3 envSun;       // direct sun or moon light color
varying vec3 envAmbient;   // sky light color
varying vec3 envFog;       // haze color in this vertex's direction
varying float envNight;    // how much moonlit colors fade toward blue-gray

#ifdef VERTEX_SHADER
void computeEnvironment(vec3 viewPos) {
    #if defined NETHER || defined END
        envSun = vec3(0.0);
        envAmbient = vec3(0.0);
        envNight = 0.0;
        envFog = vec3(0.0);
    #else
        vec3 up = upDir();
        vec3 sunDir = normalize(sunPosition);
        float sunElev = dot(sunDir, up);
        envSun = directLightColorFrom(up, sunDir);
        envAmbient = ambientColorFrom(sunElev);
        envNight = (1.0 - dayFactor(sunElev)) * 0.60;
        envFog = fogTint(viewPos, up, sunDir, sunElev);
    #endif
}
#endif
