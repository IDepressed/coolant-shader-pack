"""Rough emulation of Iris' legacy->core GLSL conversion, then compile with Mesa.
Catches identifiers that become reserved words or functions that change meaning
when Iris upgrades #version 120 shaders to a core profile."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
import glctx
from validate import ROOT, DIMS, PROFILES, build_source, programs_in

glctx.make_context()
from OpenGL import GL  # noqa: E402

VS_HEADER = """
in vec4 iris_Position_; in vec4 iris_Color_; in vec4 iris_UV0_; in vec4 iris_UV2_; in vec3 iris_Normal_;
uniform mat4 iris_ModelViewMat; uniform mat4 iris_ProjMat; uniform mat3 iris_NormalMat;
uniform mat4 iris_TextureMat0; uniform mat4 iris_TextureMat1;
"""
FS_HEADER = "\nlayout(location = 0) out vec4 iris_FragData0;\n"


def to_core(src, stage):
    lines = src.split("\n")
    body = "\n".join(lines[1:])
    if stage == "vsh":
        body = re.sub(r"\bvarying\b", "out", body)
        body = re.sub(r"\battribute\b", "in", body)
        body = body.replace("ftransform()", "(iris_ProjMat * iris_ModelViewMat * iris_Position_)")
        body = body.replace("gl_Vertex", "iris_Position_").replace("gl_Color", "iris_Color_")
        body = body.replace("gl_MultiTexCoord0", "iris_UV0_").replace("gl_MultiTexCoord1", "iris_UV2_")
        body = body.replace("gl_Normal", "iris_Normal_").replace("gl_NormalMatrix", "iris_NormalMat")
        body = body.replace("iris_Normal_Matrix", "iris_NormalMat")
        body = body.replace("gl_ModelViewMatrix", "iris_ModelViewMat").replace("gl_ProjectionMatrix", "iris_ProjMat")
        body = body.replace("gl_TextureMatrix[0]", "iris_TextureMat0").replace("gl_TextureMatrix[1]", "iris_TextureMat1")
        header = VS_HEADER
    else:
        body = re.sub(r"\bvarying\b", "in", body)
        body = body.replace("gl_FragColor", "gl_FragData[0]")
        used = sorted(set(int(n) for n in re.findall(r"gl_FragData\[(\d)\]", body))) or [0]
        body = re.sub(r"gl_FragData\[(\d)\]", r"iris_FragData\1", body)
        header = "".join(f"\nlayout(location = {n}) out vec4 iris_FragData{n};" for n in used) + "\n"
    body = re.sub(r"\btexture2D\b", "texture", body)
    return "#version 330 core\n" + header + body


def main():
    errors = 0
    n = 0
    for pname, prof in PROFILES.items():
        for folder in DIMS:
            d = os.path.join(ROOT, folder) if folder else ROOT
            for prog in programs_in(d):
                for stage, t in (("vsh", GL.GL_VERTEX_SHADER), ("fsh", GL.GL_FRAGMENT_SHADER)):
                    src = to_core(build_source(os.path.join(d, f"{prog}.{stage}"), prof), stage)
                    sh = GL.glCreateShader(t)
                    GL.glShaderSource(sh, src)
                    GL.glCompileShader(sh)
                    n += 1
                    if not GL.glGetShaderiv(sh, GL.GL_COMPILE_STATUS):
                        errors += 1
                        log = GL.glGetShaderInfoLog(sh)
                        print(f"[core FAIL] {pname} {folder or 'overworld'} {prog}.{stage}:\n{log.decode() if isinstance(log, bytes) else log}")
                    GL.glDeleteShader(sh)
    print(f"core-profile emulation: {n} stages compiled, errors: {errors}")
    return errors


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
