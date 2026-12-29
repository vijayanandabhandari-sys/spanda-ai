export class ApiError extends Error { constructor(code, status) { super(code); this.code = code; this.status = status } }

async function raw(method, path, body) {
  const form = body instanceof FormData
  let r
  try {
    r = await fetch('/api' + path, {
      method, credentials: 'same-origin',
      headers: { 'X-Spanda': '1', ...(body && !form ? { 'Content-Type': 'application/json' } : {}) },
      body: form ? body : body && JSON.stringify(body),
    })
  } catch { throw new ApiError('offline', 0) }
  const data = await r.json().catch(() => ({}))
  if (!r.ok) throw new ApiError(typeof data.detail === 'string' ? data.detail : 'generic', r.status)
  return data
}

let session
export const startSession = () => (session ??= raw('POST', '/session').catch((e) => { session = undefined; throw e }))
export const forgetSession = () => { session = undefined }
export async function api(method, path, body) {
  await startSession()
  return raw(method, path, body)
}
export const get = (p) => api('GET', p)
export const post = (p, b) => api('POST', p, b ?? {})

// Work handed from one screen to the report screen: { file, text, origin: 'camera'|'upload'|'text', demo, place }
export const pending = { current: null }

// Camera photos are shrunk on the phone to save data. Uploads stay untouched so a saved location survives.
export async function shrink(file) {
  if (file.size < 900_000) return file
  try {
    const bmp = await createImageBitmap(file, { imageOrientation: 'from-image' })
    const k = Math.min(1, 1600 / Math.max(bmp.width, bmp.height))
    const c = Object.assign(document.createElement('canvas'), { width: bmp.width * k, height: bmp.height * k })
    c.getContext('2d').drawImage(bmp, 0, 0, c.width, c.height)
    const b = await new Promise((ok) => c.toBlob(ok, 'image/jpeg', 0.85))
    return b ? new File([b], 'photo.jpg', { type: 'image/jpeg' }) : file
  } catch { return file }
}
