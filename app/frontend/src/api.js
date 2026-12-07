// Gọi backend FastAPI (app/backend/main.py). Hợp đồng API: bảng trong app/README.md.
// Mọi hàm trả về Promise. Lỗi HTTP được đổi thành Error với message lấy từ `detail` của backend,
// để giao diện hiện đúng lý do (ví dụ "Đã có món tên ... trong danh mục.").

// Địa chỉ backend: đặt VITE_API_URL trong app/frontend/.env.local nếu backend không ở cổng 8000.
export const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')

/** Đổi `detail` của FastAPI (chuỗi, hoặc danh sách lỗi kiểm tra kiểu 422) thành một câu đọc được. */
function formatDetail(detail) {
  if (!detail) return ''
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return detail.map((d) => `${(d.loc || []).slice(-1)[0] ?? ''}: ${d.msg}`).join('; ')
  return JSON.stringify(detail)
}

async function request(path, options = {}) {
  let res
  try {
    res = await fetch(`${API_URL}${path}`, options)
  } catch {
    throw new Error(`Không kết nối được backend ở ${API_URL}. Đã chạy "uvicorn app.backend.main:app --port 8000" chưa?`)
  }
  const isJson = res.headers.get('content-type')?.includes('application/json')
  const body = isJson ? await res.json() : null
  if (!res.ok) {
    const error = new Error(formatDetail(body?.detail) || `Lỗi ${res.status}`)
    error.status = res.status
    throw error
  }
  return body
}

/** {status, backbone, device, n_products, n_keys, threshold, shots} */
export const getHealth = () => request('/api/health')

/** [{product_id, name, n_images, example_url, prompt_name, source}] */
export const listProducts = () => request('/api/products')

/** Gợi ý top-k cho một ảnh. Trả {top_k: [{product_id, name, score, example_url}], uncertain, latency_ms}. */
export function predict(imageBlob, k = 3) {
  const form = new FormData()
  form.append('image', imageBlob, 'capture.jpg')
  return request(`/api/predict?k=${k}`, { method: 'POST', body: form })
}

/** Thêm món: tên hiển thị, tên cho prompt CLIP (tuỳ chọn), danh sách ảnh (Blob/File). */
export function addProduct({ name, promptName, images }) {
  const form = new FormData()
  form.append('name', name)
  if (promptName) form.append('prompt_name', promptName)
  images.forEach((blob, i) => form.append('images', blob, `shot_${i + 1}.jpg`))
  return request('/api/products', { method: 'POST', body: form })
}

export const deleteProduct = (productId) =>
  request(`/api/products/${encodeURIComponent(productId)}`, { method: 'DELETE' })

/** Kế hoạch lượt thử của một người (màn hình Thử nghiệm). */
export const getStudyPlan = (participantId, nPerMode) =>
  request(`/api/study/trials?participant_id=${encodeURIComponent(participantId)}&n_per_mode=${nPerMode}`)

/** Ghi một lượt chọn của user test. */
export const logStudy = (entry) =>
  request('/api/study/log', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(entry),
  })

/** Tải một ảnh (ví dụ ảnh thử nghiệm) về dạng Blob, để vừa hiện lên vừa gửi đi dự đoán. */
export async function fetchBlob(url) {
  let res
  try {
    res = await fetch(url)
  } catch {
    throw new Error(`Không tải được ảnh ${url}`)
  }
  if (!res.ok) throw new Error(`Không tải được ảnh (${res.status})`)
  return res.blob()
}
