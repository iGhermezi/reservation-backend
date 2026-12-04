<script setup>
import { onMounted, onBeforeUnmount, ref } from 'vue'
import { vertexSource, fragmentSource } from '../../../shaders/meshGradient'

const canvas = ref(null)
let stop = () => {}

onMounted(() => {
  stop = startShader(canvas.value)
})

onBeforeUnmount(() => {
  stop()
})

function compile(gl, type, source) {
  const shader = gl.createShader(type)
  gl.shaderSource(shader, source)
  gl.compileShader(shader)
  return gl.getShaderParameter(shader, gl.COMPILE_STATUS) ? shader : null
}

function startShader(element) {
  const gl = element.getContext('webgl', { antialias: false, alpha: false })
  if (!gl) return () => {}

  const vertex = compile(gl, gl.VERTEX_SHADER, vertexSource)
  const fragment = compile(gl, gl.FRAGMENT_SHADER, fragmentSource)
  if (!vertex || !fragment) return () => {}

  const program = gl.createProgram()
  gl.attachShader(program, vertex)
  gl.attachShader(program, fragment)
  gl.linkProgram(program)
  gl.deleteShader(vertex)
  gl.deleteShader(fragment)
  gl.useProgram(program)

  const buffer = gl.createBuffer()
  gl.bindBuffer(gl.ARRAY_BUFFER, buffer)
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW)

  const position = gl.getAttribLocation(program, 'a_position')
  gl.enableVertexAttribArray(position)
  gl.vertexAttribPointer(position, 2, gl.FLOAT, false, 0, 0)

  const resolutionUniform = gl.getUniformLocation(program, 'u_resolution')
  const timeUniform = gl.getUniformLocation(program, 'u_time')

  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  const startTime = performance.now()

  let frame = 0
  let visible = document.visibilityState === 'visible'
  let inView = true
  let disposed = false

  function resize() {
    const rect = element.getBoundingClientRect()
    const ratio = Math.min(window.devicePixelRatio || 1, 1.5)
    let width = Math.max(1, Math.round(rect.width * ratio))
    let height = Math.max(1, Math.round(rect.height * ratio))
    const shrink = Math.min(1, Math.sqrt(1200000 / (width * height)))
    width = Math.max(1, Math.round(width * shrink))
    height = Math.max(1, Math.round(height * shrink))

    if (element.width !== width || element.height !== height) {
      element.width = width
      element.height = height
      gl.viewport(0, 0, width, height)
    }
  }

  function schedule() {
    if (!disposed && visible && inView && frame === 0) {
      frame = requestAnimationFrame(draw)
    }
  }

  function draw(now) {
    frame = 0
    if (disposed || !visible || !inView) return

    resize()
    gl.uniform2f(resolutionUniform, element.width, element.height)
    gl.uniform1f(timeUniform, reduceMotion ? 0 : ((now - startTime) / 1000) * 0.5)
    gl.drawArrays(gl.TRIANGLES, 0, 3)

    if (!reduceMotion) schedule()
  }

  function pause() {
    if (frame !== 0) {
      cancelAnimationFrame(frame)
      frame = 0
    }
  }

  const resizeObserver = new ResizeObserver(schedule)
  resizeObserver.observe(element)

  const intersectionObserver = new IntersectionObserver(([entry]) => {
    inView = entry ? entry.isIntersecting : true
    if (inView) schedule()
    else pause()
  })
  intersectionObserver.observe(element)

  function onVisibility() {
    visible = document.visibilityState === 'visible'
    if (visible) schedule()
    else pause()
  }
  document.addEventListener('visibilitychange', onVisibility)

  schedule()

  return () => {
    disposed = true
    pause()
    resizeObserver.disconnect()
    intersectionObserver.disconnect()
    document.removeEventListener('visibilitychange', onVisibility)
    gl.deleteBuffer(buffer)
    gl.deleteProgram(program)
    const lose = gl.getExtension('WEBGL_lose_context')
    if (lose) lose.loseContext()
  }
}
</script>

<template>
  <canvas ref="canvas" class="shader" aria-hidden="true"></canvas>
</template>

<style scoped>
.shader {
  display: block;
  width: 100%;
  height: 100%;
}
</style>
