"""Render a small synthetic Minecraft-like scene through the real Coolant programs
(gbuffers_terrain -> deferred -> gbuffers_water -> final), emulating Iris' pipeline.
Usage: python3 preview.py out.png [scenario] [profile]
"""
import math
import re
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
import glctx  # noqa: E402

glctx.make_context()
from OpenGL import GL  # noqa: E402
from validate import ROOT, PROFILES, build_source, enabled_options  # noqa: E402

W, H = 960, 600
FOV = 70.0
NEAR, FAR_PLANE = 0.05, 1024.0
RENDER_DIST = 128.0


# ------------------------------------------------------------------ math
def perspective(fovy, aspect, near, far):
    f = 1.0 / math.tan(math.radians(fovy) / 2)
    m = np.zeros((4, 4), dtype=np.float32)
    m[0, 0] = f / aspect
    m[1, 1] = f
    m[2, 2] = (far + near) / (near - far)
    m[2, 3] = 2 * far * near / (near - far)
    m[3, 2] = -1
    return m


def view_matrix(yaw_deg, pitch_deg):
    """Minecraft-style camera rotation. yaw 0 looks toward -Z (north), 90 toward -X (west)."""
    yaw, pitch = math.radians(yaw_deg), math.radians(pitch_deg)
    fwd = np.array([-math.sin(yaw) * math.cos(pitch), math.sin(pitch), -math.cos(yaw) * math.cos(pitch)])
    up = np.array([0.0, 1.0, 0.0])
    right = np.cross(fwd, up)
    right /= np.linalg.norm(right)
    u = np.cross(right, fwd)
    m = np.identity(4, dtype=np.float32)
    m[0, :3], m[1, :3], m[2, :3] = right, u, -fwd
    return m


# ------------------------------------------------------------------ scene
class Mesh:
    def __init__(self):
        self.pos, self.nrm, self.col, self.uv, self.lm, self.ent, self.mid = [], [], [], [], [], [], []

    def quad(self, corners, normal, color, lm_raw, ent=0.0, uv_scale=(1, 1), ao=(1, 1, 1, 1)):
        us, vs = uv_scale
        uvs = [(0, vs), (us, vs), (us, 0), (0, 0)]   # v grows downward like Minecraft's atlas
        mid = (us / 2, vs / 2)
        for i, (c, uvv) in enumerate(zip(corners, uvs)):
            self.pos.append(c)
            self.nrm.append(normal)
            self.col.append((*color, ao[i]))
            self.uv.append(uvv)
            self.lm.append(lm_raw[i] if isinstance(lm_raw[0], (tuple, list)) else lm_raw)
            self.ent.append((ent, 0, 0, 1))
            self.mid.append((*mid, 0, 1))

    def arrays(self):
        f = lambda a: np.array(a, dtype=np.float32)
        return dict(pos=f(self.pos), nrm=f(self.nrm), col=f(self.col), uv=f(self.uv), lm=f(self.lm),
                    ent=f(self.ent), mid=f(self.mid))


GRASS_TOP = (0.31, 0.43, 0.20)    # grass texture average x plains biome tint
DIRT = (0.50, 0.36, 0.25)
STONE = (0.47, 0.47, 0.47)
PLANKS = (0.62, 0.49, 0.30)
LOG = (0.42, 0.33, 0.20)
LEAVES = (0.22, 0.31, 0.10)       # leaves texture average x plains foliage tint
SAND = (0.86, 0.81, 0.62)
WATER_TINT = (0.25, 0.46, 0.89)   # plains water color #3F76E4
GLOWSTONE = (0.80, 0.63, 0.40)


def box(mesh, x0, y0, z0, x1, y1, z1, top, side, lm_fn, ent=0.0, faces="tbnsew"):
    def L(p):
        return lm_fn(p)
    sx, sy, sz = x1 - x0, y1 - y0, z1 - z0
    if "t" in faces:
        c = [(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)]
        mesh.quad(c, (0, 1, 0), top, [L(p) for p in c], ent, (sx, sz))
    if "b" in faces:
        c = [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]
        mesh.quad(c, (0, -1, 0), side, [L(p) for p in c], ent, (sx, sz))
    if "s" in faces:  # +z
        c = [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        mesh.quad(c, (0, 0, 1), side, [L(p) for p in c], ent, (sx, sy))
    if "n" in faces:  # -z
        c = [(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)]
        mesh.quad(c, (0, 0, -1), side, [L(p) for p in c], ent, (sx, sy))
    if "e" in faces:  # +x
        c = [(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)]
        mesh.quad(c, (1, 0, 0), side, [L(p) for p in c], ent, (sz, sy))
    if "w" in faces:  # -x
        c = [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)]
        mesh.quad(c, (-1, 0, 0), side, [L(p) for p in c], ent, (sz, sy))


def build_scene(nosky=False):
    g = -1.62  # ground top, camera eye at y=0
    torch = np.array([6.5, g + 0.5, -8.5])
    glow = np.array([-1.5, g + 0.5, -4.5])

    def lm(p):
        p = np.array(p)
        sky = 15
        if 4.9 < p[0] < 9.1 and -11.1 < p[2] < -5.9 and p[1] < g + 3.05:   # inside the hut
            sky = 11
        if -9.1 < p[0] < -4.9 and -11.1 < p[2] < -6.9 and p[1] < g + 3.6:  # under the tree
            sky = 13
        if -4 <= p[0] <= 3 and -15 <= p[2] <= -6 and p[1] < g - 0.2:      # under the pool's water
            sky = 15 - int(round(g - p[1]))
        dist = min(np.abs(p - torch).sum(), np.abs(p - glow).sum() + 0.5)
        block = max(0.0, 14.0 - dist)
        return (block * 16.0, 0.0 if nosky else sky * 16.0)

    opaque, water = Mesh(), Mesh()
    pool = (-4, -15, 3, -6)     # x0, z0, x1, z1 (water region)
    for x in range(-24, 24):
        for z in range(-40, 8):
            if pool[0] <= x < pool[2] and pool[1] <= z < pool[3]:
                box(opaque, x, g - 3, z, x + 1, g - 2, z + 1, SAND, SAND, lm, faces="t")
                water.quad([(x, g - 0.12, z + 1), (x + 1, g - 0.12, z + 1), (x + 1, g - 0.12, z), (x, g - 0.12, z)],
                           (0, 1, 0), WATER_TINT, [lm((x, g, z))] * 4, 10001.0)
                continue
            faces = "t"
            # pool walls: expose dirt sides facing the water
            if pool[1] <= z < pool[3] and x == pool[0] - 1: faces += "e"
            if pool[1] <= z < pool[3] and x == pool[2]: faces += "w"
            if pool[0] <= x < pool[2] and z == pool[1] - 1: faces += "s"
            if pool[0] <= x < pool[2] and z == pool[3]: faces += "n"
            box(opaque, x, g - 3 if faces != "t" else g - 1, z, x + 1, g, z + 1, GRASS_TOP, DIRT, lm, faces=faces)
    # far ground as big tiles
    for x in range(-128, 128, 16):
        for z in range(-160, 8, 16):
            if -24 <= x < 24 and -40 <= z < 8:
                continue
            box(opaque, x, g - 1, z, x + 16, g, z + 16, GRASS_TOP, DIRT, lm, faces="t")
    # hills in the distance
    for i, (hx, hz, hh) in enumerate([(-60, -110, 18), (-20, -130, 26), (30, -120, 14), (70, -95, 20)]):
        box(opaque, hx, g, hz, hx + 30, g + hh, hz + 24, GRASS_TOP, STONE, lm, faces="tsnew")
    # stone hut with plank roof
    box(opaque, 5, g, -11, 9, g + 3, -6, STONE, STONE, lm, faces="nsew")
    box(opaque, 4.5, g + 3, -11.5, 9.5, g + 3.5, -5.5, PLANKS, PLANKS, lm)
    # tree
    box(opaque, -7.5, g, -9.5, -6.5, g + 4, -8.5, LOG, LOG, lm, faces="nsew")
    box(opaque, -9.5, g + 3, -11.5, -4.5, g + 5, -6.5, LEAVES, LEAVES, lm, ent=10002.0)
    # glowstone block and a stone pillar near the camera
    box(opaque, -2, g, -5, -1, g + 1, -4, GLOWSTONE, GLOWSTONE, lm, ent=10006.0)
    box(opaque, 1, g, -4, 2, g + 2, -3, STONE, STONE, lm, faces="tnsew")
    # stone tower behind the pool (shows up in water reflections and casts a long shadow)
    box(opaque, 0, g, -18, 2, g + 6, -16, STONE, STONE, lm, faces="tnsew")
    # floating platform 20 blocks up (tests the shadow height limit)
    box(opaque, -2, g + 20, -18, 2, g + 21, -14, STONE, STONE, lm)
    return opaque.arrays(), water.arrays()


# ------------------------------------------------------------------ GL helpers
def make_texture_noise():
    rng = np.random.default_rng(3)
    img = (rng.uniform(0.78, 1.0, (16, 16, 1)) * np.ones((1, 1, 3))).astype(np.float32)
    img = np.concatenate([img, np.ones((16, 16, 1), np.float32)], axis=2)
    tex = GL.glGenTextures(1)
    GL.glBindTexture(GL.GL_TEXTURE_2D, tex)
    GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGBA8, 16, 16, 0, GL.GL_RGBA, GL.GL_FLOAT, img)
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_NEAREST)
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MAG_FILTER, GL.GL_NEAREST)
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_WRAP_S, GL.GL_REPEAT)
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_WRAP_T, GL.GL_REPEAT)
    return tex


def color_target():
    tex = GL.glGenTextures(1)
    GL.glBindTexture(GL.GL_TEXTURE_2D, tex)
    levels = int(math.floor(math.log2(max(W, H)))) + 1
    GL.glTexStorage2D(GL.GL_TEXTURE_2D, levels, GL.GL_R11F_G11F_B10F, W, H)
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_LINEAR_MIPMAP_LINEAR)
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MAG_FILTER, GL.GL_LINEAR)
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_WRAP_S, GL.GL_CLAMP_TO_EDGE)
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_WRAP_T, GL.GL_CLAMP_TO_EDGE)
    return tex


def depth_target():
    tex = GL.glGenTextures(1)
    GL.glBindTexture(GL.GL_TEXTURE_2D, tex)
    GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_DEPTH_COMPONENT32F, W, H, 0, GL.GL_DEPTH_COMPONENT, GL.GL_FLOAT, None)
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_NEAREST)
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MAG_FILTER, GL.GL_NEAREST)
    return tex


def fbo(color, depth=None):
    f = GL.glGenFramebuffers(1)
    GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, f)
    GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER, GL.GL_COLOR_ATTACHMENT0, GL.GL_TEXTURE_2D, color, 0)
    if depth:
        GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER, GL.GL_DEPTH_ATTACHMENT, GL.GL_TEXTURE_2D, depth, 0)
    assert GL.glCheckFramebufferStatus(GL.GL_FRAMEBUFFER) == GL.GL_FRAMEBUFFER_COMPLETE
    return f


def fbo_depth_only(depth):
    f = GL.glGenFramebuffers(1)
    GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, f)
    GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER, GL.GL_DEPTH_ATTACHMENT, GL.GL_TEXTURE_2D, depth, 0)
    GL.glDrawBuffer(GL.GL_NONE)
    GL.glReadBuffer(GL.GL_NONE)
    return f


_prog_cache = {}


def program(name, profile, folder=""):
    key = (name, profile, folder)
    if key in _prog_cache:
        return _prog_cache[key]
    d = os.path.join(ROOT, folder) if folder else ROOT
    p = GL.glCreateProgram()
    for ext, t in (("vsh", GL.GL_VERTEX_SHADER), ("fsh", GL.GL_FRAGMENT_SHADER)):
        sh = GL.glCreateShader(t)
        GL.glShaderSource(sh, build_source(os.path.join(d, f"{name}.{ext}"), PROFILES[profile]))
        GL.glCompileShader(sh)
        if not GL.glGetShaderiv(sh, GL.GL_COMPILE_STATUS):
            raise RuntimeError(GL.glGetShaderInfoLog(sh))
        GL.glAttachShader(p, sh)
    GL.glBindAttribLocation(p, 10, "mc_Entity")
    GL.glBindAttribLocation(p, 11, "mc_midTexCoord")
    GL.glLinkProgram(p)
    if not GL.glGetProgramiv(p, GL.GL_LINK_STATUS):
        raise RuntimeError(GL.glGetProgramInfoLog(p))
    _prog_cache[key] = p
    return p


def set_uniforms(p, u):
    GL.glUseProgram(p)
    for k, v in u.items():
        loc = GL.glGetUniformLocation(p, k)
        if loc < 0:
            continue
        if isinstance(v, np.ndarray) and v.shape == (4, 4):
            GL.glUniformMatrix4fv(loc, 1, GL.GL_TRUE, v)
        elif isinstance(v, tuple) and len(v) == 3:
            GL.glUniform3f(loc, *v)
        elif isinstance(v, tuple) and len(v) == 4:
            GL.glUniform4f(loc, *v)
        elif isinstance(v, tuple) and len(v) == 2 and all(isinstance(x, int) for x in v):
            GL.glUniform2i(loc, *v)
        elif isinstance(v, int):
            GL.glUniform1i(loc, v)
        else:
            GL.glUniform1f(loc, float(v))


def draw_mesh(a):
    GL.glEnableClientState(GL.GL_VERTEX_ARRAY)
    GL.glVertexPointer(3, GL.GL_FLOAT, 0, a["pos"])
    GL.glEnableClientState(GL.GL_NORMAL_ARRAY)
    GL.glNormalPointer(GL.GL_FLOAT, 0, a["nrm"])
    GL.glEnableClientState(GL.GL_COLOR_ARRAY)
    GL.glColorPointer(4, GL.GL_FLOAT, 0, a["col"])
    GL.glClientActiveTexture(GL.GL_TEXTURE0)
    GL.glEnableClientState(GL.GL_TEXTURE_COORD_ARRAY)
    GL.glTexCoordPointer(2, GL.GL_FLOAT, 0, a["uv"])
    GL.glClientActiveTexture(GL.GL_TEXTURE1)
    GL.glEnableClientState(GL.GL_TEXTURE_COORD_ARRAY)
    GL.glTexCoordPointer(2, GL.GL_FLOAT, 0, a["lm"])
    GL.glEnableVertexAttribArray(10)
    GL.glVertexAttribPointer(10, 4, GL.GL_FLOAT, GL.GL_FALSE, 0, a["ent"])
    GL.glEnableVertexAttribArray(11)
    GL.glVertexAttribPointer(11, 4, GL.GL_FLOAT, GL.GL_FALSE, 0, a["mid"])
    GL.glDrawArrays(GL.GL_QUADS, 0, len(a["pos"]))
    GL.glDisableVertexAttribArray(10)
    GL.glDisableVertexAttribArray(11)
    GL.glClientActiveTexture(GL.GL_TEXTURE1)
    GL.glDisableClientState(GL.GL_TEXTURE_COORD_ARRAY)
    GL.glClientActiveTexture(GL.GL_TEXTURE0)


def fullscreen_quad():
    GL.glMatrixMode(GL.GL_PROJECTION)
    GL.glLoadIdentity()
    GL.glOrtho(0, 1, 0, 1, -1, 1)
    GL.glMatrixMode(GL.GL_MODELVIEW)
    GL.glLoadIdentity()
    GL.glBegin(GL.GL_QUADS)
    for x, y in ((0, 0), (1, 0), (1, 1), (0, 1)):
        GL.glMultiTexCoord2f(GL.GL_TEXTURE0, x, y)
        GL.glVertex3f(x, y, 0)
    GL.glEnd()


# ------------------------------------------------------------------ scenarios
SCENARIOS = {
    # name: sunAngle, yaw, pitch, rain, eyeInWater, camera y offset, moonPhase
    "noon":     dict(sun=0.22, yaw=0, pitch=-8, rain=0.0),
    "morning":  dict(sun=0.07, yaw=-60, pitch=-5, rain=0.0),
    "sunset":   dict(sun=0.485, yaw=60, pitch=-4, rain=0.0),
    "dusk":     dict(sun=0.52, yaw=60, pitch=-4, rain=0.0),
    "night":    dict(sun=0.75, yaw=0, pitch=-8, rain=0.0),
    "rain":     dict(sun=0.22, yaw=0, pitch=-8, rain=1.0),
    "sky":      dict(sun=0.30, yaw=30, pitch=35, rain=0.0),
    "water":    dict(sun=0.40, yaw=10, pitch=-35, rain=0.0, pos=(0.0, 1.5, -2.0)),
    "underwater": dict(sun=0.25, yaw=0, pitch=0, rain=0.0, eye=1, pos=(0.0, -2.6, -8.0)),
    "cave":     dict(sun=0.25, yaw=0, pitch=-8, rain=0.0, nosky=True),
    # Warm-profile checks
    "shadows":  dict(sun=0.17, yaw=25, pitch=-14, rain=0.0),
    "morning_shadows": dict(sun=0.06, yaw=35, pitch=-9, rain=0.0),
    "platform_shadow": dict(sun=0.17, yaw=50, pitch=-48, rain=0.0, pos=(-4.0, 10.0, -6.0)),
    "water_reflect": dict(sun=0.30, yaw=0, pitch=-7, rain=0.0, pos=(-0.5, -0.9, -4.5)),
    "nether":   dict(sun=0.25, yaw=0, pitch=-8, rain=0.0, dim="world-1", nosky=True, fog=(0.33, 0.03, 0.03)),
    "end":      dict(sun=0.25, yaw=0, pitch=10, rain=0.0, dim="world1", nosky=True, fog=(0.0, 0.0, 0.0)),
}


SHADOW_NEAR, SHADOW_FAR = 0.05, 256.0     # Iris' orthographic shadow projection (ShadowMatrices tests)
SHADOW_CAMERA_DISTANCE = 100.0            # Iris places the shadow camera 100 blocks toward the light


def read_const(name, default):
    text = open(os.path.join(ROOT, "lib", "shadow_settings.glsl")).read() \
        if os.path.exists(os.path.join(ROOT, "lib", "shadow_settings.glsl")) else ""
    m = re.search(rf"const \w+ {name} = ([\d.]+);", text)
    return float(m.group(1)) if m else default


def ortho(l, r, b, t, n, f):
    m = np.identity(4, dtype=np.float32)
    m[0, 0], m[1, 1], m[2, 2] = 2 / (r - l), 2 / (t - b), -2 / (f - n)
    m[0, 3], m[1, 3], m[2, 3] = -(r + l) / (r - l), -(t + b) / (t - b), -(f + n) / (f - n)
    return m


def look_at(eye, center, up):
    fwd = center - eye
    fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, up)
    right /= np.linalg.norm(right)
    u = np.cross(right, fwd)
    m = np.identity(4, dtype=np.float32)
    m[0, :3], m[1, :3], m[2, :3] = right, u, -fwd
    m[:3, 3] = -m[:3, :3] @ eye
    return m


def load_matrices(proj, mv):
    GL.glMatrixMode(GL.GL_PROJECTION)
    GL.glLoadMatrixf(proj.T)
    GL.glMatrixMode(GL.GL_MODELVIEW)
    GL.glLoadMatrixf(mv.T)


def render(out_path, scenario="noon", profile="COOL", time=12.0):
    s = SCENARIOS[scenario]
    opts = enabled_options(PROFILES[profile])
    opaque, water = build_scene(s.get('nosky', False))
    dim = s.get('dim', '')
    folder = os.path.join(ROOT, dim) if dim else ROOT
    use_shadows = "SHADOWS" in opts and os.path.exists(os.path.join(folder, "shadow.vsh"))
    use_composite = "WATER_SSR" in opts and os.path.exists(os.path.join(folder, "composite.vsh"))

    proj = perspective(FOV, W / H, NEAR, FAR_PLANE)
    view = view_matrix(s["yaw"], s["pitch"])
    cam_off = np.array(s.get("pos", (0.0, 0.0, 0.0)))
    model = np.identity(4, dtype=np.float32)
    model[:3, 3] = -cam_off                # world (player-relative) -> camera-relative
    mv = view @ model

    a = 2 * math.pi * s["sun"]
    sun_w = np.array([math.cos(a), math.sin(a), 0.0])
    sun_v = (view[:3, :3] @ sun_w) * 100
    moon_v = -sun_v
    light_v = sun_v if s["sun"] < 0.5 else moon_v
    light_w = sun_w if s["sun"] < 0.5 else -sun_w
    eye = s.get("eye", 0)
    sky_eye = 240 if eye == 0 else 200

    shadow_res = int(read_const("shadowMapResolution", 1024))
    shadow_dist = read_const("shadowDistance", 48.0)
    shadow_mv = look_at(light_w * SHADOW_CAMERA_DISTANCE, np.zeros(3), np.array([0.0, 0.0, 1.0]))
    shadow_proj = ortho(-shadow_dist, shadow_dist, -shadow_dist, shadow_dist, SHADOW_NEAR, SHADOW_FAR)

    uni = {
        "gbufferModelView": view, "gbufferModelViewInverse": np.linalg.inv(view).astype(np.float32),
        "gbufferProjection": proj, "gbufferProjectionInverse": np.linalg.inv(proj).astype(np.float32),
        "shadowModelView": shadow_mv, "shadowModelViewInverse": np.linalg.inv(shadow_mv).astype(np.float32),
        "shadowProjection": shadow_proj, "shadowProjectionInverse": np.linalg.inv(shadow_proj).astype(np.float32),
        "cameraPosition": (float(100 + cam_off[0]), float(70 + cam_off[1]), float(100 + cam_off[2])),
        "sunPosition": tuple(map(float, sun_v)), "moonPosition": tuple(map(float, moon_v)),
        "shadowLightPosition": tuple(map(float, light_v)),
        "fogColor": s.get("fog", (0.70, 0.82, 1.0) if eye == 0 else (0.02, 0.02, 0.2)),
        "rainStrength": s["rain"], "wetness": s["rain"], "frameTimeCounter": time,
        "viewWidth": float(W), "viewHeight": float(H), "far": RENDER_DIST, "near": NEAR,
        "nightVision": 0.0, "blindness": 0.0, "darknessFactor": 0.0, "screenBrightness": 0.5,
        "moonPhase": 0, "isEyeInWater": eye, "heldBlockLightValue": 0, "heldBlockLightValue2": 0,
        "eyeBrightnessSmooth": (0, 0 if s.get("nosky") else sky_eye), "renderStage": 0,
        # texture units: 0 gtexture/colortex0, 1 depthtex0, 2 shadow map, 3 colortex1, 4 depthtex1
        "gtexture": 0, "colortex0": 0, "depthtex0": 1, "shadowtex0": 2, "shadowtex1": 2,
        "colortex1": 3, "depthtex1": 4,
    }

    noise = make_texture_noise()
    lmm = np.identity(4, dtype=np.float32) * (1 / 256)
    lmm[3, 3] = 1
    lmm[0, 3] = lmm[1, 3] = 0.03125
    GL.glActiveTexture(GL.GL_TEXTURE1)
    GL.glMatrixMode(GL.GL_TEXTURE)
    GL.glLoadMatrixf(lmm.T)
    GL.glActiveTexture(GL.GL_TEXTURE0)
    GL.glMatrixMode(GL.GL_TEXTURE)
    GL.glLoadIdentity()
    GL.glMatrixMode(GL.GL_MODELVIEW)

    # 0) shadow pass (Warm): opaque terrain from the light's view into a depth texture
    shadow_tex = None
    if use_shadows:
        shadow_tex = GL.glGenTextures(1)
        GL.glBindTexture(GL.GL_TEXTURE_2D, shadow_tex)
        GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_DEPTH_COMPONENT32F, shadow_res, shadow_res, 0,
                        GL.GL_DEPTH_COMPONENT, GL.GL_FLOAT, None)
        for prm, val in ((GL.GL_TEXTURE_MIN_FILTER, GL.GL_NEAREST), (GL.GL_TEXTURE_MAG_FILTER, GL.GL_NEAREST),
                         (GL.GL_TEXTURE_WRAP_S, GL.GL_CLAMP_TO_EDGE), (GL.GL_TEXTURE_WRAP_T, GL.GL_CLAMP_TO_EDGE)):
            GL.glTexParameteri(GL.GL_TEXTURE_2D, prm, val)
        shadow_col = GL.glGenTextures(1)
        GL.glBindTexture(GL.GL_TEXTURE_2D, shadow_col)
        GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGBA8, shadow_res, shadow_res, 0, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, None)
        fS = GL.glGenFramebuffers(1)
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, fS)
        GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER, GL.GL_COLOR_ATTACHMENT0, GL.GL_TEXTURE_2D, shadow_col, 0)
        GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER, GL.GL_DEPTH_ATTACHMENT, GL.GL_TEXTURE_2D, shadow_tex, 0)
        GL.glViewport(0, 0, shadow_res, shadow_res)
        GL.glClearColor(1, 1, 1, 1)
        GL.glClearDepth(1.0)
        GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)
        GL.glEnable(GL.GL_DEPTH_TEST)
        GL.glDepthFunc(GL.GL_LEQUAL)
        load_matrices(shadow_proj, shadow_mv @ model)
        GL.glBindTexture(GL.GL_TEXTURE_2D, noise)
        p = program("shadow", profile, dim)
        set_uniforms(p, uni)
        draw_mesh(opaque)
        GL.glDisable(GL.GL_DEPTH_TEST)
        GL.glDeleteFramebuffers(1, [fS])
        GL.glDeleteTextures(1, [shadow_col])
    GL.glViewport(0, 0, W, H)

    def bind_shadow():
        GL.glActiveTexture(GL.GL_TEXTURE2)
        GL.glBindTexture(GL.GL_TEXTURE_2D, shadow_tex or 0)
        GL.glActiveTexture(GL.GL_TEXTURE0)

    colA, colB, depth = color_target(), color_target(), depth_target()
    fA, fB = fbo(colA, depth), fbo(colB, depth)

    # 1) opaque terrain into colortex0 (A), cleared to black like the pack asks
    GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, fA)
    GL.glClearColor(0, 0, 0, 1)
    GL.glClearDepth(1.0)
    GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)
    GL.glEnable(GL.GL_DEPTH_TEST)
    GL.glDepthFunc(GL.GL_LEQUAL)
    load_matrices(proj, mv)
    GL.glBindTexture(GL.GL_TEXTURE_2D, noise)
    bind_shadow()
    p = program("gbuffers_terrain", profile, dim)
    set_uniforms(p, uni)
    draw_mesh(opaque)

    # 2) deferred: sky into empty pixels, A -> B
    GL.glDisable(GL.GL_DEPTH_TEST)
    GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, fB)
    GL.glActiveTexture(GL.GL_TEXTURE0)
    GL.glBindTexture(GL.GL_TEXTURE_2D, colA)
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_LINEAR)
    GL.glActiveTexture(GL.GL_TEXTURE1)
    GL.glBindTexture(GL.GL_TEXTURE_2D, depth)
    GL.glActiveTexture(GL.GL_TEXTURE0)
    GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER, GL.GL_DEPTH_ATTACHMENT, GL.GL_TEXTURE_2D, 0, 0)
    p = program("deferred", profile, dim)
    set_uniforms(p, uni)
    GL.glDepthMask(GL.GL_FALSE)
    fullscreen_quad()
    GL.glDepthMask(GL.GL_TRUE)
    GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER, GL.GL_DEPTH_ATTACHMENT, GL.GL_TEXTURE_2D, depth, 0)

    # depthtex1: opaque-only depth, copied right before the translucent pass
    depth1 = None
    col1 = None
    if use_composite:
        depth1 = depth_target()
        fD = fbo_depth_only(depth1)
        GL.glBindFramebuffer(GL.GL_READ_FRAMEBUFFER, fB)
        GL.glBindFramebuffer(GL.GL_DRAW_FRAMEBUFFER, fD)
        GL.glBlitFramebuffer(0, 0, W, H, 0, 0, W, H, GL.GL_DEPTH_BUFFER_BIT, GL.GL_NEAREST)
        GL.glDeleteFramebuffers(1, [fD])
        # colortex1 (RGBA16, cleared to 0) as a second draw buffer for the water pass
        col1 = GL.glGenTextures(1)
        GL.glBindTexture(GL.GL_TEXTURE_2D, col1)
        GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGBA16, W, H, 0, GL.GL_RGBA, GL.GL_UNSIGNED_SHORT, None)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_NEAREST)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MAG_FILTER, GL.GL_NEAREST)
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, fB)
        GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER, GL.GL_COLOR_ATTACHMENT1, GL.GL_TEXTURE_2D, col1, 0)
        GL.glDrawBuffers(2, [GL.GL_COLOR_ATTACHMENT0, GL.GL_COLOR_ATTACHMENT1])
        GL.glClearBufferfv(GL.GL_COLOR, 1, [0.0, 0.0, 0.0, 0.0])

    # 3) water (translucent) into B, depth-tested against terrain, alpha blended
    GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, fB)
    GL.glActiveTexture(GL.GL_TEXTURE1)
    GL.glBindTexture(GL.GL_TEXTURE_2D, 0)
    GL.glActiveTexture(GL.GL_TEXTURE0)
    GL.glBindTexture(GL.GL_TEXTURE_2D, noise)
    bind_shadow()
    GL.glEnable(GL.GL_DEPTH_TEST)
    GL.glEnable(GL.GL_BLEND)
    GL.glBlendFuncSeparate(GL.GL_SRC_ALPHA, GL.GL_ONE_MINUS_SRC_ALPHA, GL.GL_ONE, GL.GL_ONE_MINUS_SRC_ALPHA)
    load_matrices(proj, mv)
    p = program("gbuffers_water", profile, dim)
    set_uniforms(p, uni)
    draw_mesh(water)
    GL.glDisable(GL.GL_BLEND)
    GL.glDisable(GL.GL_DEPTH_TEST)

    scene_tex = colB
    extra = []
    # 3b) composite (Warm): water reflects blocks; reads colortex0/1, depthtex0/1
    if use_composite:
        GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER, GL.GL_COLOR_ATTACHMENT1, GL.GL_TEXTURE_2D, 0, 0)
        GL.glDrawBuffers(1, [GL.GL_COLOR_ATTACHMENT0])
        colC = color_target()
        fC = fbo(colC)
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, fC)
        for unit, tex in ((0, colB), (1, depth), (3, col1), (4, depth1)):
            GL.glActiveTexture(GL.GL_TEXTURE0 + unit)
            GL.glBindTexture(GL.GL_TEXTURE_2D, tex)
        GL.glActiveTexture(GL.GL_TEXTURE0)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_LINEAR)
        p = program("composite", profile, dim)
        set_uniforms(p, uni)
        fullscreen_quad()
        for unit in (1, 3, 4):
            GL.glActiveTexture(GL.GL_TEXTURE0 + unit)
            GL.glBindTexture(GL.GL_TEXTURE_2D, 0)
        GL.glActiveTexture(GL.GL_TEXTURE0)
        scene_tex = colC
        extra += [fC]
        if os.environ.get("DEBUG_SSR"):
            GL.glBindTexture(GL.GL_TEXTURE_2D, col1)
            raw = GL.glGetTexImage(GL.GL_TEXTURE_2D, 0, GL.GL_RGBA, GL.GL_UNSIGNED_SHORT)
            arr = np.frombuffer(raw, np.uint16).reshape(H, W, 4)[::-1]
            Image.fromarray((arr[:, :, :3] >> 8).astype(np.uint8)).save("/tmp/debug_colortex1.png")
            print("colortex1 water pixels:", int((arr[:, :, 1] > 256).sum()), "max weight:", arr[:, :, 1].max() / 65535)
            for name, tex in (("before", colB), ("after", colC)):
                GL.glBindTexture(GL.GL_TEXTURE_2D, tex)
                h = GL.glGetTexImage(GL.GL_TEXTURE_2D, 0, GL.GL_RGB, GL.GL_FLOAT)
                np.save(f"/tmp/debug_{name}.npy", np.frombuffer(h, np.float32).reshape(H, W, 3)[::-1])

    # 4) final: mipmaps for bloom, tonemap to an 8-bit target
    GL.glBindTexture(GL.GL_TEXTURE_2D, scene_tex)
    GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_LINEAR_MIPMAP_LINEAR)
    GL.glGenerateMipmap(GL.GL_TEXTURE_2D)
    out_tex = GL.glGenTextures(1)
    GL.glBindTexture(GL.GL_TEXTURE_2D, out_tex)
    GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGBA8, W, H, 0, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, None)
    fOut = fbo(out_tex)
    GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, fOut)
    GL.glBindTexture(GL.GL_TEXTURE_2D, scene_tex)
    p = program("final", profile, dim)
    set_uniforms(p, uni)
    fullscreen_quad()
    data = GL.glReadPixels(0, 0, W, H, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE)
    img = np.frombuffer(data, np.uint8).reshape(H, W, 4)[::-1, :, :3]
    Image.fromarray(img).save(out_path)

    GL.glBindTexture(GL.GL_TEXTURE_2D, scene_tex)
    hdr = GL.glGetTexImage(GL.GL_TEXTURE_2D, 0, GL.GL_RGB, GL.GL_FLOAT)
    hdr = np.frombuffer(hdr, np.float32).reshape(H, W, 3)[::-1]
    GL.glDeleteFramebuffers(3 + len(extra), [fA, fB, fOut] + extra)
    textures = [colA, colB, depth, out_tex, noise] + [t for t in (shadow_tex, depth1, col1) if t]
    if scene_tex != colB:
        textures.append(scene_tex)
    GL.glDeleteTextures(len(textures), textures)
    return img, hdr


if __name__ == "__main__":
    out = sys.argv[1]
    sc = sys.argv[2] if len(sys.argv) > 2 else "noon"
    prof = sys.argv[3] if len(sys.argv) > 3 else "COOL"
    img, hdr = render(out, sc, prof)
    print(sc, prof, "HDR p50/p99/max:", np.percentile(hdr, 50), np.percentile(hdr, 99), hdr.max(),
          "LDR mean:", img.mean())
