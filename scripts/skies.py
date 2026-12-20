"""Films the skies from the shaders in skies/: python scripts/skies.py [name ...]

Only needed after changing a shader. It runs them in Chrome, so it wants a real graphics card and `pip install playwright`.
"""
import base64
import io
import sys
from pathlib import Path

import av
import numpy as np
from playwright.sync_api import sync_playwright

from bake import FRAMES, linear, save
from contributions import W
from light import SNOW_SKY_HEIGHT
from themes import THEMES

SKIES = Path(__file__).resolve().parent.parent / "skies"
# name: shader, clear night, ground theme, card units high, pixels per unit, snowfall, compression
FILMS = {
    "clouds": ("winter", False, "winter", 1188, .5, 0, 34),
    "aurora": ("winter", True, "winter", 1188, .5, 0, 34),
    "hills": ("hills", False, "holidays", 320, 1.25, 0, 32),
    "hills-clear": ("hills", True, "holidays", 320, 1.25, 0, 32),
    "snow-light": ("snow-light", False, "winter", SNOW_SKY_HEIGHT, .75, .35, 32),
    "snow-steady": ("snow-steady", False, "winter", SNOW_SKY_HEIGHT, .75, .68, 34),
    "snow-heavy": ("snow-heavy", False, "winter", SNOW_SKY_HEIGHT, .75, 1, 28),
}
STAGE = """({shader, clear, ground, wide, high, scale, snowfall}) => {
  const c = document.createElement('canvas'); c.width = wide; c.height = high
  const gl = c.getContext('webgl2', {preserveDrawingBuffer: true, antialias: false}), p = gl.createProgram()
  const whole = `#version 300 es\\nvoid main(){ gl_Position = vec4(vec2((gl_VertexID << 1) & 2, gl_VertexID & 2) * 2. - 1., 0., 1.); }`
  for (const [kind, source] of [[gl.VERTEX_SHADER, whole], [gl.FRAGMENT_SHADER, shader]]) {
    const s = gl.createShader(kind); gl.shaderSource(s, source); gl.compileShader(s)
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s))
    gl.attachShader(p, s) }
  gl.linkProgram(p); gl.useProgram(p); const u = (n) => gl.getUniformLocation(p, n)
  gl.uniform1f(u('scale'), scale); gl.uniform1f(u('high'), high); gl.uniform1i(u('clear'), clear); gl.uniform3fv(u('ground'), ground)
  gl.uniform1f(u('snowfall'), snowfall)
  window.frame = (t) => { gl.uniform1f(u('t'), t); gl.drawArrays(gl.TRIANGLES, 0, 3); return c.toDataURL('image/png').split(',')[1] } }"""


def film(page, shader, clear, theme, high, scale, snowfall):
    page.evaluate(STAGE, {"shader": (SKIES / "common.glsl").read_text() + (SKIES / f"{shader}.glsl").read_text(),
                          "clear": clear, "ground": linear(THEMES[theme]["palette"]["ground"]).tolist(),
                          "wide": round(W * scale), "high": round(high * scale), "scale": scale, "snowfall": snowfall})
    for i in range(FRAMES):
        png = io.BytesIO(base64.b64decode(page.evaluate("(t) => frame(t)", i / FRAMES)))
        yield next(av.open(png).decode(video=0)).to_ndarray(format="rgb24") / 255


if __name__ == "__main__":
    with sync_playwright() as p:
        page = p.chromium.launch(channel="chrome", args=["--enable-gpu"]).new_page()
        for name in sys.argv[1:] or FILMS:
            *shot, crf = FILMS[name]
            save(np.stack([*film(page, *shot)]), SKIES / f"{name}.avif", crf)
            print(f"skies/{name}.avif {(SKIES / f'{name}.avif').stat().st_size // 1024} KB")
