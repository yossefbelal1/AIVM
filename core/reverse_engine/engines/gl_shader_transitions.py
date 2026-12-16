#!/usr/bin/env python3
"""Layer 2 GPU GLSL Transition Engine (`gl_shader_transitions.py`) powered by ModernGL.

Renders MIT `gl-transitions/*.glsl` shaders natively on the GPU (RTX / OpenGL 3.3+)
with:
- Automatic uniform parsing & sane visual defaults (restraining Glitch/Burn intensities).
- Cubic-Bezier / Exponential snappy easing over short durations (0.18s-0.38s).
- Mirror-clamp UV boundary protection inside `getFromColor`/`getToColor` so zooms/spins
  never leak black border edges.
- Single-frame midpoint audit (`render_transition_midpoint`) and full video clip bridge
  (`render_transition_bridge`, `concat_with_glsl_transitions`).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path
from typing import Any

import cv2
import moderngl
import numpy as np
from PIL import Image, ImageDraw, ImageFont

DEFAULT_SHADERS_DIR = Path(__file__).absolute().parents[1] / "shaders" / "gl_transitions"

VERTEX_SHADER = """
#version 330
in vec2 in_pos;
out vec2 uv;
void main() {
    uv = in_pos * 0.5 + 0.5;
    gl_Position = vec4(in_pos, 0.0, 1.0);
}
"""

FRAGMENT_WRAPPER = """
#version 330
precision highp float;
in vec2 uv;
out vec4 fragColor;

uniform sampler2D from_tex;
uniform sampler2D to_tex;
uniform float progress;
uniform float ratio;

vec2 _mirrorUV(vec2 p) {
    vec2 m = mod(p, 2.0);
    return mix(m, 2.0 - m, step(1.0, m));
}

vec4 getFromColor(vec2 p) {
    return texture(from_tex, _mirrorUV(p));
}

vec4 getToColor(vec2 p) {
    return texture(to_tex, _mirrorUV(p));
}

{shader_body}

void main() {
    fragColor = transition(uv);
}
"""

# Restrained defaults ensuring editorial taste (e.g., restrained glitch, bright directional optics)
UNIFORM_OVERRIDES: dict[str, dict[str, Any]] = {
    "GlitchDisplace": {"intensity": 0.30},
    "GlitchMemories": {"intensity": 0.30},
    "Directional": {"direction": (1.0, 0.0)},
    "DirectionalEased": {"direction": (-1.0, 0.0)},
    "DirectionalWarp": {"direction": (-1.0, 0.0)},
    "DirectionalScaled": {"direction": (1.0, 0.0)},
    "FadeColor": {"color": (0.05, 0.05, 0.06), "colorPhase": 0.35},
    "CrossZoom": {"strength": 0.38},
    "LinearBlur": {"intensity": 0.14},
}


def cubic_bezier_ease(t: float, p1x: float = 0.22, p1y: float = 1.0, p2x: float = 0.36, p2y: float = 1.0) -> float:
    """Fast snap ease-out curve matching CapCut/Apple HIG velocity."""
    t = max(0.0, min(1.0, float(t)))
    # Solve x(u) = t by simple Newton/bisection then evaluate y(u)
    lo, hi = 0.0, 1.0
    for _ in range(12):
        u = 0.5 * (lo + hi)
        inv = 1.0 - u
        x = 3.0 * inv * inv * u * p1x + 3.0 * inv * u * u * p2x + u * u * u
        if x < t:
            lo = u
        else:
            hi = u
    u = 0.5 * (lo + hi)
    inv = 1.0 - u
    return float(3.0 * inv * inv * u * p1y + 3.0 * inv * u * u * p2y + u * u * u)


def _parse_uniforms(glsl_src: str, shader_name: str) -> dict[str, Any]:
    """Parse `uniform <type> <name>; // = <default>` lines from gl-transitions source."""
    parsed: dict[str, Any] = {}
    pat = re.compile(r"^\s*uniform\s+(float|int|bool|vec2|vec3|vec4|ivec2)\s+([A-Za-z0-9_]+)\s*;\s*(?://\s*=\s*(.+))?", re.MULTILINE)
    for typ, name, comment in pat.findall(glsl_src):
        if name in ("progress", "ratio", "from", "to"):
            continue
        val: Any = None
        if comment:
            c = comment.strip()
            nums = re.findall(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", c)
            if typ == "bool":
                val = "true" in c.lower()
            elif typ == "int" and nums:
                val = int(float(nums[0]))
            elif typ == "float" and nums:
                val = float(nums[0])
            elif typ in ("vec2", "vec3", "vec4") and nums:
                need = int(typ[-1])
                arr = [float(x) for x in nums[:need]]
                while len(arr) < need:
                    arr.append(arr[-1] if arr else 0.0)
                val = tuple(arr)
        if val is None:
            if typ == "bool":
                val = False
            elif typ == "int":
                val = 1
            elif typ == "float":
                val = 0.5
            elif typ == "vec2":
                val = (1.0, 0.0)
            elif typ == "vec3":
                val = (0.95, 0.72, 0.25)
            elif typ == "vec4":
                val = (1.0, 1.0, 1.0, 1.0)
            elif typ == "ivec2":
                val = (8, 8)
        parsed[name] = val

    overrides = UNIFORM_OVERRIDES.get(shader_name, {})
    for k, v in overrides.items():
        if k in parsed:
            parsed[k] = v
    return parsed


def _prepare_glsl_source(raw_glsl: str) -> str:
    # Strip #ifdef GL_ES blocks or precision lines that break desktop GLSL 330 core
    lines = []
    for ln in raw_glsl.splitlines():
        s = ln.strip()
        if s.startswith("precision "):
            continue
        lines.append(ln)
    body = "\n".join(lines)
    # Replace texture2D -> texture just in case
    body = re.sub(r"\btexture2D\b", "texture", body)
    return body


class GLTransitionEngine:
    def __init__(self, width: int = 1080, height: int = 1920, shaders_dir: Path | None = None):
        self.width = int(width)
        self.height = int(height)
        self.shaders_dir = shaders_dir or DEFAULT_SHADERS_DIR
        self.ctx = moderngl.create_standalone_context()
        self.quad = self.ctx.buffer(np.array([
            -1.0, -1.0,
             1.0, -1.0,
            -1.0,  1.0,
             1.0,  1.0,
        ], dtype="f4").tobytes())
        self.fbo_tex = self.ctx.texture((self.width, self.height), 4)
        self.fbo = self.ctx.framebuffer(color_attachments=[self.fbo_tex])
        self._prog_cache: dict[str, tuple[moderngl.Program, moderngl.VertexArray, dict[str, Any]]] = {}

    def _get_program(self, shader_name: str) -> tuple[moderngl.Program, moderngl.VertexArray, dict[str, Any]]:
        if shader_name in self._prog_cache:
            return self._prog_cache[shader_name]
        sp = self.shaders_dir / f"{shader_name}.glsl"
        if not sp.exists():
            raise FileNotFoundError(f"Shader not found: {sp}")
        raw = sp.read_text(encoding="utf-8", errors="replace")
        uniforms = _parse_uniforms(raw, shader_name)
        frag = FRAGMENT_WRAPPER.replace("{shader_body}", _prepare_glsl_source(raw))
        prog = self.ctx.program(vertex_shader=VERTEX_SHADER, fragment_shader=frag)
        vao = self.ctx.simple_vertex_array(prog, self.quad, "in_pos")
        self._prog_cache[shader_name] = (prog, vao, uniforms)
        return prog, vao, uniforms

    def _upload_bgr(self, bgr: np.ndarray) -> moderngl.Texture:
        if bgr.shape[1] != self.width or bgr.shape[0] != self.height:
            bgr = cv2.resize(bgr, (self.width, self.height), interpolation=cv2.INTER_AREA)
        # Flip vertically so GL uv (0,0)=bottom-left matches standard top-down image upright
        rgb = cv2.cvtColor(cv2.flip(bgr, 0), cv2.COLOR_BGR2RGB)
        tex = self.ctx.texture((self.width, self.height), 3, rgb.tobytes())
        tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
        return tex

    def render_frame(
        self,
        shader_name: str,
        bgr_from: np.ndarray,
        bgr_to: np.ndarray,
        progress: float,
        extra_uniforms: dict[str, Any] | None = None,
    ) -> np.ndarray:
        prog, vao, base_uniforms = self._get_program(shader_name)
        t_from = self._upload_bgr(bgr_from)
        t_to = self._upload_bgr(bgr_to)
        t_from.use(location=0)
        t_to.use(location=1)

        self.fbo.use()
        self.ctx.viewport = (0, 0, self.width, self.height)
        self.ctx.clear(0.0, 0.0, 0.0, 1.0)

        if "from_tex" in prog:
            prog["from_tex"].value = 0
        if "to_tex" in prog:
            prog["to_tex"].value = 1
        if "progress" in prog:
            prog["progress"].value = float(max(0.0, min(1.0, progress)))
        if "ratio" in prog:
            prog["ratio"].value = float(self.width) / float(max(1, self.height))

        merged = dict(base_uniforms)
        if extra_uniforms:
            merged.update(extra_uniforms)
        for k, v in merged.items():
            if k in prog:
                try:
                    prog[k].value = v
                except Exception:
                    pass

        vao.render(moderngl.TRIANGLE_STRIP)
        raw = self.fbo.read(components=3)
        t_from.release()
        t_to.release()
        arr = np.frombuffer(raw, dtype=np.uint8).reshape(self.height, self.width, 3)
        return cv2.cvtColor(cv2.flip(arr, 0), cv2.COLOR_RGB2BGR)

    def render_clip_bridge(
        self,
        shader_name: str,
        frames_a: list[np.ndarray],
        frames_b: list[np.ndarray],
        ease_fn=cubic_bezier_ease,
        extra_uniforms: dict[str, Any] | None = None,
    ) -> list[np.ndarray]:
        n = min(len(frames_a), len(frames_b))
        out: list[np.ndarray] = []
        for i in range(n):
            t_lin = (i + 0.5) / float(max(1, n))
            p = ease_fn(t_lin)
            out.append(self.render_frame(shader_name, frames_a[i], frames_b[i], p, extra_uniforms=extra_uniforms))
        return out

    def close(self) -> None:
        for prog, vao, _ in self._prog_cache.values():
            vao.release()
            prog.release()
        self._prog_cache.clear()
        self.fbo.release()
        self.fbo_tex.release()
        self.quad.release()
        self.ctx.release()


def audit_all_shaders(
    img_a_path: Path,
    img_b_path: Path,
    out_sheet: Path,
    shaders_dir: Path | None = None,
    progress: float = 0.50,
    thumb_w: int = 216,
    thumb_h: int = 384,
) -> dict[str, Any]:
    """Compile and render midpoint (50%) frame for every `.glsl` shader and save visual matrix + compile report."""
    sdir = shaders_dir or DEFAULT_SHADERS_DIR
    bgr_a = cv2.imread(str(img_a_path))
    bgr_b = cv2.imread(str(img_b_path))
    if bgr_a is None or bgr_b is None:
        raise FileNotFoundError("Audit images missing.")

    eng = GLTransitionEngine(width=540, height=960, shaders_dir=sdir)
    ok_list: list[tuple[str, np.ndarray, float]] = []
    failed: list[dict[str, str]] = []

    for sp in sorted(sdir.glob("*.glsl")):
        name = sp.stem
        try:
            frm = eng.render_frame(name, bgr_a, bgr_b, progress)
            # Check black border leakage (mean of outer 4px border vs center)
            gray = cv2.cvtColor(frm, cv2.COLOR_BGR2GRAY)
            edge_luma = float(np.mean([gray[:4, :].mean(), gray[-4:, :].mean(), gray[:, :4].mean(), gray[:, -4:].mean()]))
            ok_list.append((name, frm, round(edge_luma, 1)))
        except Exception as exc:
            failed.append({"shader": name, "error": str(exc)[:180]})
    eng.close()

    if ok_list:
        cols = 8
        rows = (len(ok_list) + cols - 1) // cols
        hdr = 28
        canvas = Image.new("RGB", (cols * (thumb_w + 10) + 10, rows * (thumb_h + hdr + 10) + 10), (16, 18, 22))
        dr = ImageDraw.Draw(canvas)
        try:
            font = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 14)
        except Exception:
            font = ImageFont.load_default()
        for idx, (name, frm, edge_luma) in enumerate(ok_list):
            r_p, c_p = idx // cols, idx % cols
            x0 = 10 + c_p * (thumb_w + 10)
            y0 = 10 + r_p * (thumb_h + hdr + 10)
            clr = (255, 110, 110) if edge_luma < 12.0 else (120, 235, 255)
            dr.text((x0 + 4, y0 + 4), f"{name[:20]} (E={edge_luma})", fill=clr, font=font)
            im = Image.fromarray(cv2.cvtColor(frm, cv2.COLOR_BGR2RGB)).resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
            canvas.paste(im, (x0, y0 + hdr))
        out_sheet.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(out_sheet, quality=90)

    return {
        "ok": True,
        "gpu_renderer": moderngl.create_standalone_context().info.get("GL_RENDERER"),
        "compiled_count": len(ok_list),
        "failed_count": len(failed),
        "compiled_shaders": [{"name": n, "edge_luma": e} for n, _, e in ok_list],
        "failed": failed,
        "contact_sheet": str(out_sheet),
    }


def render_transition_demo_video(
    clip_a: Path,
    clip_b: Path,
    shader_name: str,
    out_mp4: Path,
    trans_sec: float = 0.28,
    width: int = 1080,
    height: int = 1920,
) -> dict[str, Any]:
    """Render a 1s GPU transition test between clip_a (tail) and clip_b (head)."""
    cap_a = cv2.VideoCapture(str(clip_a))
    cap_b = cv2.VideoCapture(str(clip_b))
    fps = 30.0
    n_trans = max(4, int(round(trans_sec * fps)))
    n_pre = 12
    n_post = 12

    a_all: list[np.ndarray] = []
    while len(a_all) < n_pre + n_trans + 5:
        ok, f = cap_a.read()
        if not ok:
            break
        a_all.append(cv2.resize(f, (width, height)))
    b_all: list[np.ndarray] = []
    while len(b_all) < n_post + n_trans + 5:
        ok, f = cap_b.read()
        if not ok:
            break
        b_all.append(cv2.resize(f, (width, height)))
    cap_a.release()
    cap_b.release()

    if len(a_all) < n_pre + n_trans or len(b_all) < n_post + n_trans:
        raise RuntimeError("Input clips too short for 1s transition test.")

    eng = GLTransitionEngine(width=width, height=height)
    bridge = eng.render_clip_bridge(shader_name, a_all[n_pre : n_pre + n_trans], b_all[:n_trans])
    eng.close()

    frames = a_all[:n_pre] + bridge + b_all[n_trans : n_trans + n_post]
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-pix_fmt", "bgr24", "-s", f"{width}x{height}", "-r", f"{fps:.2f}", "-i", "-",
            "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", str(out_mp4),
        ],
        stdin=subprocess.PIPE,
    )
    for frm in frames:
        if proc.stdin:
            proc.stdin.write(frm.tobytes())
    if proc.stdin:
        proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg encode failed rc={rc}")
    return {"ok": True, "shader": shader_name, "frames": len(frames), "out_mp4": str(out_mp4)}


def main() -> int:
    ap = argparse.ArgumentParser(description="GPU ModernGL GLSL Transition Renderer & Visual Auditor.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    au = sub.add_parser("audit")
    au.add_argument("--img-a", required=True, type=Path)
    au.add_argument("--img-b", required=True, type=Path)
    au.add_argument("--out-sheet", required=True, type=Path)
    au.add_argument("--progress", type=float, default=0.50)

    td = sub.add_parser("test-1s")
    td.add_argument("--clip-a", required=True, type=Path)
    td.add_argument("--clip-b", required=True, type=Path)
    td.add_argument("--shader", default="CrossZoom")
    td.add_argument("--out", required=True, type=Path)

    args = ap.parse_args()
    if args.cmd == "audit":
        res = audit_all_shaders(args.img_a, args.img_b, args.out_sheet, progress=args.progress)
    else:
        res = render_transition_demo_video(args.clip_a, args.clip_b, args.shader, args.out)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
