/*
    Coolant - shadow map settings (only used when Shadows are on).
    Iris reads these lines directly. shadowDistance also limits how far terrain is
    drawn into the shadow map (shadowDistanceRenderMul = 1.0), which is what
    controls how much shadows cost.
*/

const int shadowMapResolution = 1024; // [512 1024 1536]
const float shadowDistance = 48.0; // [32.0 48.0 64.0 96.0]
const float shadowDistanceRenderMul = 1.0;

// How strongly shadow detail is concentrated near you (0 = evenly spread). Not a menu option.
const float COOLANT_SHADOW_DISTORT = 0.6;
