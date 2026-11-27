"""Headless OpenGL compatibility context via EGL (Mesa llvmpipe), for compile tests and previews."""
import os
os.environ.setdefault("PYOPENGL_PLATFORM", "egl")
import ctypes
from OpenGL import EGL
from OpenGL import GL

_ctx = None

def make_context(width=16, height=16):
    global _ctx
    if _ctx is not None:
        return _ctx
    # Prefer the surfaceless platform (no display needed)
    EGL_PLATFORM_SURFACELESS_MESA = 0x31DD
    get_platform_display = EGL.eglGetPlatformDisplayEXT if hasattr(EGL, "eglGetPlatformDisplayEXT") else None
    dpy = None
    if get_platform_display:
        try:
            dpy = get_platform_display(EGL_PLATFORM_SURFACELESS_MESA, EGL.EGL_DEFAULT_DISPLAY, None)
        except Exception:
            dpy = None
    if not dpy:
        dpy = EGL.eglGetDisplay(EGL.EGL_DEFAULT_DISPLAY)
    major, minor = EGL.EGLint(), EGL.EGLint()
    if not EGL.eglInitialize(dpy, ctypes.pointer(major), ctypes.pointer(minor)):
        raise RuntimeError("eglInitialize failed")
    attribs = (EGL.EGLint * 7)(EGL.EGL_RENDERABLE_TYPE, EGL.EGL_OPENGL_BIT,
                               EGL.EGL_SURFACE_TYPE, EGL.EGL_PBUFFER_BIT, EGL.EGL_NONE, 0, 0)
    cfg = EGL.EGLConfig()
    n = EGL.EGLint()
    if not EGL.eglChooseConfig(dpy, attribs, ctypes.pointer(cfg), 1, ctypes.pointer(n)) or n.value == 0:
        # surfaceless: no config needed
        cfg = EGL.EGLConfig()
    EGL.eglBindAPI(EGL.EGL_OPENGL_API)
    EGL_CONTEXT_MAJOR_VERSION = 0x3098
    EGL_CONTEXT_MINOR_VERSION = 0x30FB
    EGL_CONTEXT_OPENGL_PROFILE_MASK = 0x30FD
    EGL_CONTEXT_OPENGL_COMPATIBILITY_PROFILE_BIT = 0x00000002
    cattribs = (EGL.EGLint * 7)(EGL_CONTEXT_MAJOR_VERSION, 3, EGL_CONTEXT_MINOR_VERSION, 3,
                                EGL_CONTEXT_OPENGL_PROFILE_MASK, EGL_CONTEXT_OPENGL_COMPATIBILITY_PROFILE_BIT,
                                EGL.EGL_NONE)
    ctx = EGL.eglCreateContext(dpy, cfg, EGL.EGL_NO_CONTEXT, cattribs)
    if not ctx:
        raise RuntimeError("eglCreateContext failed")
    if not EGL.eglMakeCurrent(dpy, EGL.EGL_NO_SURFACE, EGL.EGL_NO_SURFACE, ctx):
        raise RuntimeError("eglMakeCurrent failed")
    _ctx = (dpy, ctx)
    return _ctx

if __name__ == "__main__":
    make_context()
    print("GL_VERSION :", GL.glGetString(GL.GL_VERSION).decode())
    print("GL_RENDERER:", GL.glGetString(GL.GL_RENDERER).decode())
    print("GLSL       :", GL.glGetString(GL.GL_SHADING_LANGUAGE_VERSION).decode())
