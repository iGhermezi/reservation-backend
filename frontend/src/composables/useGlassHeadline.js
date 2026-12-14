import { ref, onMounted, onBeforeUnmount } from 'vue'

export const PALETTE_HEX = [
  '#121923',
  '#1C1E37',
  '#C99A55',
  '#2B3050',
  '#F4EBE6',
  '#0B0F1E',
  '#E1B574',
  '#FFF7E8',
]

export function hexToRgb(hex) {
  const m = /^#?([0-9a-f]{6})$/i.exec(hex.trim())
  const v = parseInt(m[1], 16)
  return [((v >> 16) & 255) / 255, ((v >> 8) & 255) / 255, (v & 255) / 255]
}
export const PALETTE = PALETTE_HEX.map(hexToRgb)

export function fallbackBackground(palette = PALETTE) {
  const rgba = (c, a) => 'rgba(' + c.map((v) => Math.round(v * 255)).join(',') + ',' + a + ')'
  return (
    'radial-gradient(70% 55% at 2% 0%,' + rgba(palette[6], 0.55) + ',transparent 70%),' +
    'radial-gradient(60% 50% at 75% 35%,' + rgba(palette[3], 0.7) + ',transparent 70%),' +
    'radial-gradient(50% 45% at 55% 85%,' + rgba(palette[1], 0.8) + ',transparent 70%),' +
    rgba(palette[0], 1)
  )
}

const bevelPx = (fontPx, scale) => Math.max(2, fontPx * 0.075 * scale)
const formed = (t, ms) => 1 - Math.pow(1 - Math.min(Math.max(t / ms, 0), 1), 3)
const follow = (from, to, dt, rate) => to + (from - to) * Math.exp(-rate * dt)
const orbit = (t, y) => [0.5 + 0.32 * Math.sin(t * 0.37), y + 0.07 * Math.sin(t * 0.53 + 1.1)]

const FORM_MS = 1100
const DOME = 3
const IDLE_S = 2.5
const SLOW_FRAME_S = 0.05
const SLOW_FRAMES = 8
const CRAWL_FRAME_S = 0.15

const VERT = `#version 300 es
in vec2 a_position;
out vec2 vUv;
void main() {
  vUv = a_position * 0.5 + 0.5;
  gl_Position = vec4(a_position, 0.0, 1.0);
}
`
const HEAD = `#version 300 es
precision highp float;
in vec2 vUv;
out vec4 o;
`

const FIELD =
  HEAD +
  `uniform float u_time;
uniform float u_aspect;
uniform vec3 u_c0;
uniform vec3 u_c1;
uniform vec3 u_c2;
uniform vec3 u_c3;
uniform vec3 u_c4;
uniform vec3 u_c5;
uniform vec3 u_c6;
uniform vec3 u_c7;
uniform vec2 u_focus;
uniform float u_octaves;
uniform float u_card;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
}
float fbm(vec2 p) {
  float v = 0.0;
  float a = 0.5;
  mat2 turn = mat2(0.8, 0.6, -0.6, 0.8);
  for (int i = 0; i < 5; i++) {
    if (float(i) >= u_octaves) break;
    v += a * noise(p);
    p = turn * p * 2.02;
    a *= 0.5;
  }
  return v;
}

void main() {
  vec2 p = vec2(vUv.x * u_aspect, vUv.y) * 1.2;
  float t = u_time * 0.06;
  vec2 q = vec2(fbm(p + vec2(0.0, t)), fbm(p + vec2(5.2, 1.3) - t));
  vec2 r = vec2(fbm(p + 3.5 * q + vec2(1.7, 9.2) + t * 1.4), fbm(p + 3.5 * q + vec2(8.3, 2.8) - t * 1.1));
  float f = fbm(p + 3.0 * r);

  vec3 col = u_c0;
  col = mix(col, u_c3, smoothstep(0.25, 0.72, q.x) * 0.9);
  col = mix(col, u_c1, smoothstep(0.34, 0.74, f));
  col = mix(col, u_c2, smoothstep(0.5, 0.85, r.y) * 0.55);
  col = mix(col, u_c4, smoothstep(0.55, 0.9, f * r.x * 1.8) * 0.7);

  float bands = 0.5 + 0.5 * sin((f * 7.0 + r.x * 3.0) * 3.14159);
  col *= mix(0.86, 1.1, smoothstep(0.2, 0.8, bands));

  vec2 g = (vUv - u_focus) / vec2(0.5, 0.2);
  col += u_c4 * 0.07 * exp(-dot(g, g));

  vec2 bq = (vUv - vec2(0.0, 1.0)) * vec2(u_aspect * 0.75, 1.0);
  float beam = exp(-dot(bq, bq) * 2.6);
  col += mix(u_c6, u_c4, 0.35) * 0.5 * beam + u_c7 * 0.12 * beam * beam;

  col = mix(mix(col, u_c5, 0.4), col, smoothstep(0.02, 0.62, vUv.y));
  float vig = smoothstep(0.45, 1.05, length((vUv - 0.5) * vec2(1.0, 1.15)));
  col = mix(col, u_c5, vig * 0.35);
  vec2 s = (vUv - vec2(0.5, 0.42)) / vec2(0.3, 0.2);
  col *= 1.0 - 0.2 * u_card * exp(-dot(s, s));
  o = vec4(col, 1.0);
}`

const BLUR =
  HEAD +
  `uniform sampler2D u_src;
uniform vec2 u_step;
uniform float u_radius;
uniform float u_read;
uniform float u_write;
float pick(vec4 t) {
  return u_read < 0.5 ? smoothstep(0.06, 1.0, t.r) : u_read < 1.5 ? t.r : t.b;
}
void main() {
  float sigma = max(u_radius * 0.5, 0.5);
  float sum = 0.0;
  float weights = 0.0;
  for (int i = -24; i <= 24; i++) {
    float x = float(i) * u_radius / 24.0;
    float w = exp(-0.5 * x * x / (sigma * sigma));
    sum += pick(texture(u_src, vUv + u_step * x)) * w;
    weights += w;
  }
  vec4 here = texture(u_src, vUv);
  float blurred = sum / weights;
  o = vec4(u_write < 0.5 ? blurred : here.r, here.g, u_write < 0.5 ? here.b : blurred, 1.0);
}`

const GLASS =
  HEAD +
  `uniform sampler2D u_field;
uniform sampler2D u_height;
uniform vec2 u_htexel;
uniform float u_bevel;
uniform float u_aspect;
uniform vec2 u_light;
uniform float u_glass;
uniform float u_form;
uniform vec2 u_res;
uniform float u_time;
uniform float u_edge;
uniform vec3 u_paper;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

const int NS = 25;
const vec2 SH[25] = vec2[25](vec2(0.0,0.0679),vec2(0.0536,0.1019),vec2(0.0982,0.163),vec2(0.1518,0.2446),vec2(0.2009,0.3057),vec2(0.2366,0.3505),vec2(0.2768,0.3967),vec2(0.3125,0.4321),vec2(0.3527,0.4592),vec2(0.3973,0.4823),vec2(0.442,0.5054),vec2(0.4911,0.519),vec2(0.5357,0.5217),vec2(0.5759,0.5163),vec2(0.6161,0.5054),vec2(0.6607,0.4864),vec2(0.6964,0.4592),vec2(0.7232,0.4321),vec2(0.7366,0.4117),vec2(0.7634,0.4022),vec2(0.8036,0.4035),vec2(0.8482,0.394),vec2(0.8795,0.3804),vec2(0.9107,0.3723),vec2(1.0,0.3709));

float curve(float y) {
  y = clamp(y, SH[0].x, SH[NS - 1].x);
  int i = 0;
  for (int k = 0; k < NS - 1; k++) {
    if (y >= SH[k].x) i = k;
  }
  float t = (y - SH[i].x) / (SH[i + 1].x - SH[i].x);
  float p0 = SH[max(i - 1, 0)].y;
  float p1 = SH[i].y;
  float p2 = SH[i + 1].y;
  float p3 = SH[min(i + 2, NS - 1)].y;
  return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t * t + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t * t * t);
}

float shore(float y) {
  return curve(y) + (u_edge - 0.42);
}

float ell(vec2 uv, vec2 c, vec2 ab, float ang) {
  vec2 p = (uv - c) * vec2(u_aspect, 1.0);
  float s = sin(ang);
  float co = cos(ang);
  p = vec2(co * p.x + s * p.y, -s * p.x + co * p.y);
  return (length(p / ab) - 1.0) * min(ab.x, ab.y);
}

float drops(vec2 uv) {
  float r1 = ell(uv, vec2(0.5095, 0.6585), vec2(0.0246, 0.0335), -0.35);
  float r2 = ell(uv, vec2(0.3533, 0.1652), vec2(0.0603, 0.0335), 0.2);
  float r = min(r1, r2);
  float aa = fwidth(r) * 1.2;
  return 1.0 - smoothstep(-aa, aa, r);
}

float bevel(vec2 p) {
  vec4 t = texture(u_height, p);
  float x = clamp((t.r - 0.5) * 2.0, 0.0, 1.0);
  float edge = sqrt(1.0 - (1.0 - x) * (1.0 - x));
  float dome = clamp((t.b - 0.5) * 2.0, 0.0, 1.0);
  return edge * 0.8 + dome * 0.45;
}

void main() {
  vec2 uv = vUv;
  vec2 hv = texture(u_height, uv).rg;
  float inside = smoothstep(0.08, 0.92, hv.g) * u_glass * u_form;

  vec2 dx = vec2(u_htexel.x * 2.0, 0.0);
  vec2 dy = vec2(0.0, u_htexel.y * 2.0);
  float tl = bevel(uv - dx + dy);
  float tc = bevel(uv + dy);
  float tr = bevel(uv + dx + dy);
  float ml = bevel(uv - dx);
  float mr = bevel(uv + dx);
  float bl = bevel(uv - dx - dy);
  float bc = bevel(uv - dy);
  float br = bevel(uv + dx - dy);
  vec2 grad = vec2((tr + 2.0 * mr + br) - (tl + 2.0 * ml + bl), (tl + 2.0 * tc + tr) - (bl + 2.0 * bc + br)) / 16.0 * u_bevel;
  vec3 n = normalize(vec3(-grad * 0.9, 1.0));

  vec2 toLight = (u_light - uv) * vec2(u_aspect, 1.0);
  vec3 L = normalize(vec3(toLight, 0.45));
  vec3 halfway = normalize(L + vec3(0.0, 0.0, 1.0));
  float facing = max(dot(n, halfway), 0.0);
  float pin = pow(facing, 160.0);
  float sheen = pow(facing, 24.0);
  float rim = pow(1.0 - n.z, 2.0);
  float studio = smoothstep(-0.7, 0.7, n.y);

  vec2 bend = -n.xy * 0.05 * u_form * vec2(1.0 / u_aspect, 1.0);
  vec3 through = vec3(
    texture(u_field, uv + bend * 0.84).r,
    texture(u_field, uv + bend).g,
    texture(u_field, uv + bend * 1.18).b);
  vec2 ld = normalize(toLight + 1e-5);
  float gather = rim * max(dot(normalize(n.xy + 1e-5), -ld), 0.0);
  vec3 glass = through * 0.86 + 0.06
    + rim * mix(0.28, 0.72, studio)
    + sheen * 0.16 + pin * 1.3
    + gather * vec3(1.0, 0.93, 0.82) * 0.55;
  float lip = smoothstep(0.42, 0.5, hv.r) * (1.0 - smoothstep(0.5, 0.6, hv.r));
  glass *= 1.0 - 0.28 * lip;

  vec2 away = normalize(toLight + 1e-5) * vec2(1.0 / u_aspect, 1.0);
  float shade = texture(u_height, uv + away * 0.012).r;
  vec3 sky = texture(u_field, uv).rgb;
  vec2 cell = uv * vec2(u_aspect, 1.0) * 38.0;
  vec2 id = floor(cell);
  float h = hash(id + 11.0);
  vec2 off = fract(cell) - 0.5 - (vec2(hash(id + 3.1), hash(id + 7.7)) - 0.5) * 0.6;
  float star = step(0.97, h) * smoothstep(0.09, 0.0, length(off)) * (0.55 + 0.45 * sin(u_time * 1.4 + h * 60.0));
  sky += vec3(1.0, 0.95, 0.86) * star * 0.55;

  float d = (shore(uv.y) - uv.x) * u_aspect;
  float aa = fwidth(d) * 1.2;
  float drop = drops(uv);
  float land = max(smoothstep(-aa, aa, d), drop);
  sky *= mix(0.72, 1.0, max(smoothstep(0.0, 0.06, d), drop * 0.7));
  vec2 g1 = (uv - vec2(0.8, 0.6)) * vec2(u_aspect * 0.55, 1.0);
  vec2 g2 = (uv - vec2(1.0, 0.0)) * vec2(u_aspect * 0.5, 1.2);
  vec2 g3 = (uv - vec2(1.0, 1.0)) * vec2(u_aspect * 0.5, 1.0);
  vec3 paper = u_paper + vec3(0.035, 0.032, 0.026) * exp(-dot(g1, g1) * 2.4);
  paper = mix(paper, vec3(0.94, 0.82, 0.68), 0.38 * exp(-dot(g2, g2) * 2.6));
  paper = mix(paper, vec3(0.98, 0.90, 0.72), 0.30 * exp(-dot(g3, g3) * 3.2));
  float gapOut = max(-d, 0.0);
  paper += vec3(0.90, 0.70, 0.36) * 0.11 * exp(-gapOut * 14.0) * (1.0 - land);
  vec3 bg = mix(paper, sky, land);
  float goldLine = smoothstep(0.007, 0.0, abs(d - 0.022)) * step(0.0, d);
  bg += vec3(0.88, 0.69, 0.35) * goldLine * 0.55 * land;
  bg += vec3(0.88, 0.69, 0.35) * 0.16 * exp(-max(d, 0.0) * 22.0) * land;
  bg *= 1.0 - 0.32 * smoothstep(0.1, 0.7, shade) * u_glass * mix(0.45, 1.0, land);

  vec3 col = mix(bg, glass, inside);
  col += (hash(floor(uv * u_res)) - 0.5) * 0.018;
  o = vec4(col, 1.0);
}`

function createEngine({ root, canvas, title, palette, pointer, onReady, onRestore }) {
  const gl = canvas.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false })
  if (!gl) return null
  const floatTargets = !!gl.getExtension('EXT_color_buffer_float')

  let disposed = false
  let raf = 0
  let last = 0
  let time = 0
  let inView = true
  let lite = false
  let judged = 0
  let slow = 0
  let readyAt = -1
  const light = { x: 0.5, y: 0.8 }
  const focus = { x: 0.5, y: 0.8 }
  const reduceMq = window.matchMedia('(prefers-reduced-motion: reduce)')
  const wideMq = window.matchMedia('(min-width: 900px)')

  const shader = (type, src) => {
    const s = gl.createShader(type)
    gl.shaderSource(s, src)
    gl.compileShader(s)
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error('shader: ' + gl.getShaderInfoLog(s))
    return s
  }
  const program = (frag) => {
    const prog = gl.createProgram()
    const v = shader(gl.VERTEX_SHADER, VERT)
    const f = shader(gl.FRAGMENT_SHADER, frag)
    gl.attachShader(prog, v)
    gl.attachShader(prog, f)
    gl.bindAttribLocation(prog, 0, 'a_position')
    gl.linkProgram(prog)
    gl.deleteShader(v)
    gl.deleteShader(f)
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error('link: ' + gl.getProgramInfoLog(prog))
    const u = {}
    const count = gl.getProgramParameter(prog, gl.ACTIVE_UNIFORMS)
    for (let i = 0; i < count; i++) {
      const info = gl.getActiveUniform(prog, i)
      if (info) u[info.name.replace(/^u_/, '')] = gl.getUniformLocation(prog, info.name)
    }
    return { prog, u }
  }

  const owned = { tex: [], fbo: [] }
  const makeTarget = (w, h, precise) => {
    const tex = gl.createTexture()
    const fbo = gl.createFramebuffer()
    gl.bindTexture(gl.TEXTURE_2D, tex)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE)
    if (precise && floatTargets) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, w, h, 0, gl.RGBA, gl.HALF_FLOAT, null)
    else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null)
    gl.bindFramebuffer(gl.FRAMEBUFFER, fbo)
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0)
    owned.tex.push(tex)
    owned.fbo.push(fbo)
    return { tex, fbo, w, h }
  }

  let P
  try {
    P = { field: program(FIELD), blur: program(BLUR), glass: program(GLASS) }
    const vao = gl.createVertexArray()
    gl.bindVertexArray(vao)
    const buffer = gl.createBuffer()
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer)
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW)
    gl.enableVertexAttribArray(0)
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0)
  } catch (e) {
    console.warn('[glass] WebGL2 init failed, using CSS fallback', e)
    return null
  }

  let field = null
  let blurA = null
  let blurB = null
  let maskTex = null
  let bevel = 4
  let built = ''

  const run = (p, dst, u) => {
    gl.useProgram(p.prog)
    let unit = 0
    for (const k in u) {
      const loc = p.u[k]
      if (!loc) continue
      const v = u[k]
      if (typeof v === 'number') gl.uniform1f(loc, v)
      else if (Array.isArray(v)) {
        if (v.length === 2) gl.uniform2f(loc, v[0], v[1])
        else gl.uniform3f(loc, v[0], v[1], v[2])
      } else {
        gl.activeTexture(gl.TEXTURE0 + unit)
        gl.bindTexture(gl.TEXTURE_2D, v)
        gl.uniform1i(loc, unit++)
      }
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, dst ? dst.fbo : null)
    gl.viewport(0, 0, dst ? dst.w : canvas.width, dst ? dst.h : canvas.height)
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4)
  }

  const buildMask = () => {
    if (!field) return
    const box = root.getBoundingClientRect()
    if (!box.width || !box.height) return
    const hr = title.getBoundingClientRect()
    focus.x = Math.min(Math.max((hr.left + hr.width / 2 - box.left) / box.width, 0), 1)
    focus.y = Math.min(Math.max(1 - (hr.top + hr.height / 2 - box.top) / box.height, 0), 1)

    const scale = lite ? 1 : Math.min(window.devicePixelRatio || 1, 1.5)
    const w = Math.max(1, Math.round(box.width * scale))
    const h = Math.max(1, Math.round(box.height * scale))
    const spans = Array.from(title.querySelectorAll('.ghr-word'))
    const rects = spans.map((s) => s.getBoundingClientRect())
    const cs = getComputedStyle(title)
    const layout = [w, h, scale, cs.font, cs.letterSpacing]
      .concat(spans.map((s, i) => (s.textContent || '') + '@' + Math.round(rects[i].left - box.left) + ',' + Math.round(rects[i].top - box.top)))
      .join('|')
    if (layout === built) return
    built = layout

    const cnv = document.createElement('canvas')
    cnv.width = w
    cnv.height = h
    const c = cnv.getContext('2d')
    if (!c) return
    c.fillStyle = '#000'
    c.fillRect(0, 0, w, h)
    const fontPx = parseFloat(cs.fontSize) || 64
    c.setTransform(scale, 0, 0, scale, 0, 0)
    c.font = cs.fontStyle + ' ' + cs.fontWeight + ' ' + cs.fontSize + ' ' + cs.fontFamily
    if ('letterSpacing' in c) c.letterSpacing = cs.letterSpacing === 'normal' ? '0px' : cs.letterSpacing
    c.fillStyle = '#fff'
    c.textBaseline = 'alphabetic'
    spans.forEach((span, i) => {
      const text = span.textContent || ''
      const ascent = c.measureText(text).fontBoundingBoxAscent || fontPx * 0.8
      c.fillText(text, rects[i].left - box.left, rects[i].top - box.top + ascent)
    })
    if (!maskTex) maskTex = gl.createTexture()
    gl.bindTexture(gl.TEXTURE_2D, maskTex)
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true)
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, cnv)
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE)

    if (!blurA || blurA.w !== w || blurA.h !== h) {
      for (const t of [blurA, blurB]) {
        if (!t) continue
        gl.deleteTexture(t.tex)
        gl.deleteFramebuffer(t.fbo)
      }
      blurA = makeTarget(w, h, true)
      blurB = makeTarget(w, h, true)
    }
    bevel = bevelPx(fontPx, scale)
    run(P.blur, blurA, { src: maskTex, step: [1 / w, 0], radius: bevel, read: 0, write: 0 })
    run(P.blur, blurB, { src: blurA.tex, step: [0, 1 / h], radius: bevel, read: 1, write: 0 })
    run(P.blur, blurA, { src: blurB.tex, step: [1 / w, 0], radius: bevel * DOME, read: 1, write: 1 })
    run(P.blur, blurB, { src: blurA.tex, step: [0, 1 / h], radius: bevel * DOME, read: 2, write: 1 })
  }

  const size = () => {
    const dpr = lite ? 0.65 : Math.min(window.devicePixelRatio || 1, 2)
    const w = Math.max(1, Math.round(canvas.clientWidth * dpr))
    const h = Math.max(1, Math.round(canvas.clientHeight * dpr))
    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w
      canvas.height = h
    }
    const fs = lite ? 0.25 : 0.4
    const fw = Math.max(1, Math.round(w * fs))
    const fh = Math.max(1, Math.round(h * fs))
    if (!field || field.w !== fw || field.h !== fh) {
      if (field) {
        gl.deleteTexture(field.tex)
        gl.deleteFramebuffer(field.fbo)
      }
      field = makeTarget(fw, fh, false)
    }
    built = ''
    buildMask()
  }

  const draw = () => {
    if (!field || !blurB) return
    const aspect = canvas.width / canvas.height
    run(P.field, field, {
      time,
      aspect,
      octaves: lite ? 3 : 5,
      c0: palette[0], c1: palette[1], c2: palette[2], c3: palette[3], c4: palette[4], c5: palette[5], c6: palette[6], c7: palette[7],
      focus: [focus.x, focus.y],
      card: wideMq.matches ? 0 : 1,
    })
    run(P.glass, null, {
      field: field.tex,
      height: blurB.tex,
      htexel: [1 / blurB.w, 1 / blurB.h],
      bevel,
      aspect,
      light: [light.x, light.y],
      glass: 1,
      form: reduceMq.matches || readyAt < 0 ? 1 : formed(performance.now() - readyAt, FORM_MS),
      res: [canvas.width, canvas.height],
      time,
      edge: wideMq.matches ? 0.42 : 9,
      paper: [0.965, 0.941, 0.906],
    })
  }

  const animating = () => inView && !document.hidden && !reduceMq.matches
  const frame = (now) => {
    raf = 0
    if (disposed) return
    const raw = (now - last) / 1000
    last = now
    const dt = Math.min(raw, 0.1)
    if (!lite && judged < 40 && animating()) {
      judged += 1
      if (judged > 3 && raw > SLOW_FRAME_S) slow += raw > CRAWL_FRAME_S ? 3 : 1
      if (slow >= SLOW_FRAMES) {
        lite = true
        size()
      }
    }
    if (animating()) time += dt
    const idle = (now - pointer.at) / 1000 > IDLE_S
    const [tx, ty] = idle && animating() ? orbit(time, focus.y) : [pointer.x, pointer.y]
    light.x = follow(light.x, tx, dt, idle ? 1.2 : 7)
    light.y = follow(light.y, ty, dt, idle ? 1.2 : 7)
    draw()
    const catching = Math.abs(light.x - tx) + Math.abs(light.y - ty) > 0.0015
    const visible = inView && !document.hidden
    const forming = readyAt >= 0 && performance.now() - readyAt < FORM_MS
    if (visible && (animating() || catching || forming)) raf = requestAnimationFrame(frame)
  }
  const kick = () => {
    if (raf || disposed) return
    last = performance.now()
    raf = requestAnimationFrame(frame)
  }
  const rebuild = () => {
    if (disposed) return
    buildMask()
    kick()
  }

  const onLost = (e) => {
    e.preventDefault()
    cancelAnimationFrame(raf)
    raf = 0
  }
  const onRestored = () => onRestore()
  canvas.addEventListener('webglcontextlost', onLost)
  canvas.addEventListener('webglcontextrestored', onRestored)

  size()
  onReady()
  readyAt = performance.now()
  kick()

  let pending = 0
  const observer = new ResizeObserver(() => {
    cancelAnimationFrame(pending)
    pending = requestAnimationFrame(() => {
      if (disposed) return
      size()
      kick()
    })
  })
  observer.observe(root)
  observer.observe(title)
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => rebuild())
  const io = new IntersectionObserver(([e]) => {
    inView = e.isIntersecting
    if (inView) kick()
  })
  io.observe(root)
  const onVisibility = () => !document.hidden && kick()
  document.addEventListener('visibilitychange', onVisibility)
  reduceMq.addEventListener('change', kick)
  wideMq.addEventListener('change', kick)

  const dispose = () => {
    disposed = true
    cancelAnimationFrame(raf)
    cancelAnimationFrame(pending)
    observer.disconnect()
    io.disconnect()
    document.removeEventListener('visibilitychange', onVisibility)
    reduceMq.removeEventListener('change', kick)
    wideMq.removeEventListener('change', kick)
    canvas.removeEventListener('webglcontextlost', onLost)
    canvas.removeEventListener('webglcontextrestored', onRestored)
    for (const t of owned.tex) gl.deleteTexture(t)
    for (const f of owned.fbo) gl.deleteFramebuffer(f)
    if (maskTex) gl.deleteTexture(maskTex)
    for (const p of Object.values(P)) gl.deleteProgram(p.prog)
  }

  return { kick, rebuild, dispose }
}

export function useGlassHeadline({ rootRef, canvasRef, titleRef, palette = PALETTE }) {
  const glass = ref(false)
  const pointer = { x: 0.5, y: 0.8, at: -1e9 }
  let engine = null

  function stop() {
    if (engine) engine.dispose()
    engine = null
    glass.value = false
  }
  function start() {
    const root = rootRef.value
    const canvas = canvasRef.value
    const title = titleRef.value
    if (!root || !canvas || !title) return
    engine = createEngine({
      root, canvas, title, palette, pointer,
      onReady: () => { glass.value = true },
      onRestore: () => { stop(); start() },
    })
  }

  onMounted(start)
  onBeforeUnmount(stop)

  function onPointerMove(e) {
    const root = rootRef.value
    if (!root) return
    const r = root.getBoundingClientRect()
    pointer.x = (e.clientX - r.left) / r.width
    pointer.y = 1 - (e.clientY - r.top) / r.height
    pointer.at = performance.now()
    if (engine) engine.kick()
  }
  function rebuild() {
    if (engine) engine.rebuild()
  }

  return { glass, onPointerMove, rebuild }
}
