// Turns a handful of control points (in %) into a smooth clip-path polygon.
// Every shape must have the same number of control points, so that
// the browser can morph one polygon into the next one.
function catmull(p0, p1, p2, p3, t) {
  const t2 = t * t
  const t3 = t2 * t
  return [0, 1].map(
    (i) =>
      0.5 *
      (2 * p1[i] +
        (-p0[i] + p2[i]) * t +
        (2 * p0[i] - 5 * p1[i] + 4 * p2[i] - p3[i]) * t2 +
        (-p0[i] + 3 * p1[i] - 3 * p2[i] + p3[i]) * t3)
  )
}

export function blobPolygon(controls, samples = 6) {
  const pts = []
  const last = controls.length - 1
  for (let i = 0; i < last; i++) {
    const p0 = controls[Math.max(i - 1, 0)]
    const p1 = controls[i]
    const p2 = controls[i + 1]
    const p3 = controls[Math.min(i + 2, last)]
    for (let s = 0; s < samples; s++) {
      pts.push(catmull(p0, p1, p2, p3, s / samples))
    }
  }
  pts.push(controls[last])
  const body = pts.map(([x, y]) => `${x.toFixed(2)}% ${y.toFixed(2)}%`).join(', ')
  return `polygon(${body})`
}
