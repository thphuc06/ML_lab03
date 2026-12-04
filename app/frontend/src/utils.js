// Hàm tiện ích dùng chung cho các màn hình.

/** Chuẩn hoá chuỗi để tìm kiếm: chữ thường, bỏ dấu tiếng Việt ("Cà rốt" -> "ca rot"). */
export function normalizeText(text) {
  return (text || '')
    .toLowerCase()
    .replace(/đ/g, 'd')
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .trim()
}

/** Món có khớp từ khoá không (tìm trong tên hiển thị, tên tiếng Anh và mã món, không phân biệt dấu). */
export function matchesQuery(product, query) {
  const q = normalizeText(query)
  if (!q) return true
  return [product.name, product.prompt_name, product.product_id].some((field) => normalizeText(field).includes(q))
}

/** Sắp xếp món theo tên kiểu tiếng Việt, như danh sách chọn (picklist) ở quầy. */
export const sortByName = (products) => [...products].sort((a, b) => a.name.localeCompare(b.name, 'vi'))

/** 0.873 -> "87%" */
export const formatPercent = (score) => `${Math.round(score * 100)}%`

/** 412 -> "412 ms", 2310 -> "2.31 s" */
export const formatMs = (ms) => (ms < 1000 ? `${Math.round(ms)} ms` : `${(ms / 1000).toFixed(2)} s`)

/** Trung vị của một mảng số (rỗng thì NaN). */
export function median(values) {
  if (!values.length) return NaN
  const sorted = [...values].sort((a, b) => a - b)
  const mid = Math.floor(sorted.length / 2)
  return sorted.length % 2 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2
}

/** "P01" -> "P02" (gợi ý mã người thử tiếp theo). */
export function nextParticipantId(id) {
  const match = /^P(\d+)$/.exec(id || '')
  if (!match) return 'P01'
  return `P${String(Number(match[1]) + 1).padStart(match[1].length, '0')}`
}
