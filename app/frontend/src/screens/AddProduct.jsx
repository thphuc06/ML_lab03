import { useEffect, useRef, useState } from 'react'
import { addProduct } from '../api.js'
import CameraCapture from '../components/CameraCapture.jsx'
import Notice from '../components/Notice.jsx'
import { formatMs } from '../utils.js'

const MIN_RECOMMENDED = 4

/**
 * Màn hình Thêm món: tên + vài ảnh -> món dùng được ngay, KHÔNG train lại.
 * Backend mã hoá ảnh thành key của cache Tip-Adapter và thêm vector chữ của tên vào W
 * (app/backend/catalog.py, add_product). Đây là điểm khác biệt chính so với bộ phân loại train
 * thông thường, cần quay trong video (thêm vài món rau củ Việt Nam).
 *
 * Props: maxImages (K từ /api/health), onAdded() báo cho App cập nhật số món, onGoCheckout() sang Quầy cân.
 */
export default function AddProduct({ maxImages = 16, onAdded, onGoCheckout }) {
  const [name, setName] = useState('')
  const [promptName, setPromptName] = useState('')
  const [shots, setShots] = useState([])               // [{id, blob, url}]
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const [result, setResult] = useState(null)           // {product_id, name, n_images, add_time_ms}
  const shotsRef = useRef(shots)
  const busyRef = useRef(false)   // chặn bấm đúp nút "Thêm món" (state `busy` cập nhật trễ)
  useEffect(() => {
    shotsRef.current = shots
  }, [shots])

  // Rời màn hình: giải phóng URL xem trước của các ảnh chưa gửi.
  useEffect(() => () => shotsRef.current.forEach((s) => URL.revokeObjectURL(s.url)), [])

  function addShots(blobs) {
    setResult(null)
    const room = maxImages - shots.length
    if (blobs.length > room) setError(new Error(`Mỗi món tối đa ${maxImages} ảnh: chỉ lấy thêm ${Math.max(room, 0)} ảnh.`))
    const added = blobs.slice(0, Math.max(room, 0)).map((blob) => ({
      id: crypto.randomUUID(),
      blob,
      url: URL.createObjectURL(blob),
    }))
    setShots((prev) => [...prev, ...added])
  }

  function removeShot(id) {
    setShots((prev) => {
      const shot = prev.find((s) => s.id === id)
      if (shot) URL.revokeObjectURL(shot.url)
      return prev.filter((s) => s.id !== id)
    })
  }

  async function submit(event) {
    event.preventDefault()
    if (busyRef.current) return
    setError(null)
    if (!name.trim()) return setError(new Error('Nhập tên món.'))
    if (!shots.length) return setError(new Error('Chụp hoặc tải ít nhất 1 ảnh.'))
    busyRef.current = true
    setBusy(true)
    try {
      const r = await addProduct({ name: name.trim(), promptName: promptName.trim(), images: shots.map((s) => s.blob) })
      setResult(r)
      shots.forEach((s) => URL.revokeObjectURL(s.url))
      setShots([])
      setName('')
      setPromptName('')
      onAdded?.()
    } catch (e) {
      setError(e)
    } finally {
      busyRef.current = false
      setBusy(false)
    }
  }

  return (
    <div className="two-col">
      <section className="panel">
        <h2>Ảnh mẫu của món</h2>
        <p className="muted">
          Chụp {MIN_RECOMMENDED}–{maxImages} ảnh từ nhiều góc, nhiều kiểu ánh sáng và nền khác nhau.
        </p>
        <CameraCapture onCapture={addShots} multiple disabled={busy || shots.length >= maxImages} captureLabel="Chụp thêm ảnh" />
        <div className="shot-strip">
          {shots.map((s, i) => (
            <figure key={s.id} className="shot">
              <img src={s.url} alt={`Ảnh ${i + 1}`} />
              <button type="button" className="shot-remove" onClick={() => removeShot(s.id)} aria-label="Bỏ ảnh">×</button>
            </figure>
          ))}
        </div>
        <p className={shots.length && shots.length < MIN_RECOMMENDED ? 'warn-text' : 'muted'}>
          {shots.length}/{maxImages} ảnh{shots.length && shots.length < MIN_RECOMMENDED ? ` (nên có ít nhất ${MIN_RECOMMENDED})` : ''}
        </p>
      </section>

      <section className="panel">
        <h2>Thông tin món</h2>
        <form className="form" onSubmit={submit}>
          <label>
            <span>Tên hiển thị <span className="required">*</span></span>
            <input className="input" value={name} onChange={(e) => setName(e.target.value)} placeholder="Ví dụ: Rau muống" maxLength={60} />
          </label>
          <label>
            Tên tiếng Anh cho model (nên điền)
            <input className="input" value={promptName} onChange={(e) => setPromptName(e.target.value)} placeholder="Ví dụ: water spinach" maxLength={60} />
            <span className="hint">CLIP học trên chú thích tiếng Anh. Bỏ trống thì dùng tên hiển thị.</span>
          </label>
          <button type="submit" className="btn primary" disabled={busy}>
            {busy ? 'Đang thêm...' : `Thêm món (${shots.length} ảnh)`}
          </button>
        </form>

        {error && <Notice kind="error" onClose={() => setError(null)}>{error.message}</Notice>}
        {result && (
          <Notice kind="success">
            Đã thêm <strong>{result.name}</strong> (mã <code>{result.product_id}</code>) với {result.n_images} ảnh
            trong <strong>{formatMs(result.add_time_ms)}</strong>, không train lại. Món nhận diện được ngay.
            <div className="notice-actions">
              <button type="button" className="btn primary small" onClick={onGoCheckout}>Thử nhận diện ở Quầy cân</button>
            </div>
          </Notice>
        )}
      </section>
    </div>
  )
}
