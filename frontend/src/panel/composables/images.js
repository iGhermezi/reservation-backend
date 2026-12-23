export function readImage(file, max = 1400) {
  return new Promise((resolve, reject) => {
    if (!file?.type?.startsWith('image/')) return reject(new Error('فقط فایل تصویری قابل قبول است.'))
    if (file.size > 5 * 1024 * 1024) return reject(new Error('حجم هر تصویر باید کمتر از ۵ مگابایت باشد.'))
    const url = URL.createObjectURL(file), img = new Image()
    img.onload = () => {
      const k = Math.min(1, max / Math.max(img.width, img.height)), c = document.createElement('canvas')
      c.width = Math.round(img.width * k); c.height = Math.round(img.height * k)
      const g = c.getContext('2d')
      if (!g) { URL.revokeObjectURL(url); return reject(new Error('پردازش تصویر ممکن نشد.')) }
      g.drawImage(img, 0, 0, c.width, c.height)
      URL.revokeObjectURL(url)
      resolve(c.toDataURL('image/jpeg', 0.8))
    }
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error('این تصویر خوانده نشد.')) }
    img.src = url
  })
}
