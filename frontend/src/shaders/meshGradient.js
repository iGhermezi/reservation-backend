const f = (value) => Number(value).toFixed(4)

const blobs = [
  { color: [0.106, 0.267, 0.659], x: -0.42, y: -0.04, spread: 2.4, strength: 1.0, move: 0.07 },
  { color: [0.165, 0.361, 0.753], x: -0.78, y: 0.34, spread: 4.5, strength: 0.55, move: 0.05 },
  { color: [0.059, 0.161, 0.431], x: 0.02, y: 0.36, spread: 3.0, strength: 0.9, move: 0.08 },
  { color: [0.039, 0.102, 0.271], x: 0.62, y: -0.08, spread: 2.8, strength: 1.0, move: 0.06 },
  { color: [0.231, 0.176, 0.129], x: 0.4, y: -0.42, spread: 6.0, strength: 0.45, move: 0.05 }
]

const blobCode = blobs
  .map((blob, index) => {
    const speedX = 0.35 + index * 0.11
    const speedY = 0.27 + index * 0.09
    return `  {
    vec2 center = vec2(${f(blob.x)}, ${f(blob.y)}) + ${f(blob.move)} * vec2(sin(t * ${f(speedX)} + ${f(index * 1.7)}), cos(t * ${f(speedY)} + ${f(index * 2.3)}));
    vec2 d = p - center;
    float w = exp(-dot(d, d) * ${f(blob.spread)}) * ${f(blob.strength)};
    color += vec3(${blob.color.map(f).join(', ')}) * w;
    weight += w;
  }`
  })
  .join('\n')

export const vertexSource = `attribute vec2 a_position;
void main() {
  gl_Position = vec4(a_position, 0.0, 1.0);
}`

export const fragmentSource = `#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif

uniform vec2 u_resolution;
uniform float u_time;

float hash21(vec2 p) {
  p = fract(p * vec2(234.34, 435.345));
  p += dot(p, p + 34.23);
  return fract(p.x * p.y);
}

float grainHash(vec2 p) {
  vec3 p3 = fract(vec3(p.xyx) * 0.1031);
  p3 += dot(p3, p3.yzx + 33.33);
  return fract((p3.x + p3.y) * p3.z);
}

float noise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(
    mix(hash21(i), hash21(i + vec2(1.0, 0.0)), u.x),
    mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), u.x),
    u.y);
}

float fbm(vec2 p) {
  float v = 0.0;
  float a = 0.5;
  for (int i = 0; i < 4; i++) {
    v += a * noise(p);
    p = p * 2.03 + vec2(17.0, 9.2);
    a *= 0.5;
  }
  return v;
}

vec3 shade(vec2 p, float t) {
  vec3 color = vec3(0.016, 0.035, 0.110) * 0.5;
  float weight = 0.5;
${blobCode}
  return color / weight;
}

void main() {
  float t = u_time;
  vec2 p = (gl_FragCoord.xy - 0.5 * u_resolution) / min(u_resolution.x, u_resolution.y);

  p += 0.22 * (vec2(
    fbm(p * 1.6 + vec2(t * 0.05, 0.0)),
    fbm(p * 1.6 + vec2(5.2, 1.3 - t * 0.04))) - 0.5);

  vec3 col = shade(p, t);

  float luma = dot(col, vec3(0.299, 0.587, 0.114));
  col = mix(vec3(luma), col, 1.25);

  float vd = length(gl_FragCoord.xy / u_resolution - 0.5) * 1.41421356;
  col *= 1.0 - 0.45 * smoothstep(0.35, 1.0, vd);

  col += (grainHash(gl_FragCoord.xy) - 0.5) * 0.03;

  gl_FragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}`
