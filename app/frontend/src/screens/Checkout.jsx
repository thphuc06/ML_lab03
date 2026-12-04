import { useEffect, useState } from 'react'
import { listProducts, predict } from '../api.js'
import CameraCapture from '../components/CameraCapture.jsx'
import Notice from '../components/Notice.jsx'
import ProductGrid from '../components/ProductGrid.jsx'
import SuggestionList from '../components/SuggestionList.jsx'
import { formatMs } from '../utils.js'

/**
 * Màn hình Quầy cân (luồng chính, mục 10 của tài liệu giải thích paper):
 *   1. Chụp hoặc tải ảnh món hàng không mã vạch.
 *   2. App gợi ý 3 món kèm độ tin cậy và ảnh mẫu để đối chiếu.
 *   3. Nhân viên bấm chọn. Điểm thấp ("không chắc") thì app báo và mở sẵn danh mục để tìm tay;
 *      món đúng không có trong 3 gợi ý thì cũng mở danh mục được.
 *   4. App "xuất mã hàng" (giả lập một tem in ra).
 */
export default function Checkout({ onGoAdd }) {
  const [photoUrl, setPhotoUrl] = useState(null)       // ảnh vừa chụp (để nhân viên nhìn lại)
  const [result, setResult] = useState(null)           // {top_k, uncertain, latency_ms}
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const [showCatalog, setShowCatalog] = useState(false)
  const [products, setProducts] = useState(null)       // tải khi cần tìm tay
  const [chosen, setChosen] = useState(null)           // {product_id, name, via, at}

  // Giải phóng bộ nhớ của ảnh cũ khi có ảnh mới hoặc rời màn hình.
  useEffect(() => () => photoUrl && URL.revokeObjectURL(photoUrl), [photoUrl])

  async function openCatalog() {
    setShowCatalog(true)
    if (products) return
    try {
      setProducts(await listProducts())
    } catch (e) {
      setError(e)
    }
  }

  async function handleCapture([blob]) {
    setPhotoUrl(URL.createObjectURL(blob))
    setResult(null)
    setChosen(null)
    setShowCatalog(false)
    setError(null)
    setBusy(true)
    try {
      const r = await predict(blob, 3)
      setResult(r)
      if (r.uncertain) openCatalog() // không chắc: mở sẵn danh mục để tìm tay
    } catch (e) {
      setError(e)
    } finally {
      setBusy(false)
    }
  }

  function choose(product, via) {
    setChosen({ product_id: product.product_id, name: product.name, via, at: new Date() })
  }

  function nextItem() {
    setPhotoUrl(null)
    setResult(null)
    setChosen(null)
    setShowCatalog(false)
    setError(null)
  }

  return (
    <div className="two-col">
      <section className="panel">
        <h2>1. Chụp món hàng</h2>
        <CameraCapture onCapture={handleCapture} disabled={busy} captureLabel="Chụp và nhận diện" />
        {photoUrl && <img className="photo-preview" src={photoUrl} alt="Ảnh vừa chụp" />}
      </section>

      <section className="panel">
        <h2>2. Chọn món</h2>
        {!photoUrl && !error && <p className="muted">Đặt món hàng trước camera rồi bấm "Chụp và nhận diện".</p>}
        {busy && <p className="muted">Đang nhận diện...</p>}
        {error && (
          <Notice kind="error" onClose={() => setError(null)}>
            {error.message}
            {error.status === 409 && (
              <> <button type="button" className="link" onClick={onGoAdd}>Thêm món vào danh mục</button></>
            )}
          </Notice>
        )}

        {chosen ? (
          <div className="ticket" data-testid="ticket">
            <div className="ticket-title">TEM HÀNG (giả lập)</div>
            <strong className="ticket-name">{chosen.name}</strong>
            <div>Mã hàng: <code>{chosen.product_id}</code></div>
            <div className="muted">
              {chosen.at.toLocaleTimeString('vi-VN')} · chọn bằng {chosen.via === 'top3' ? 'gợi ý của app' : 'tìm trong danh mục'}
            </div>
            <button type="button" className="btn primary" onClick={nextItem}>Món tiếp theo</button>
          </div>
        ) : (
          result && (
            <>
              {result.uncertain && (
                <Notice kind="warning">
                  App <strong>không chắc</strong> về gợi ý này: kiểm tra kỹ, hoặc tìm món trong danh mục bên dưới.
                </Notice>
              )}
              <SuggestionList suggestions={result.top_k} onSelect={(s) => choose(s, 'top3')} />
              <p className="muted small">Thời gian nhận diện: {formatMs(result.latency_ms)}</p>
              {!showCatalog && (
                <button type="button" className="btn" onClick={openCatalog}>Không có trong gợi ý: tìm trong danh mục</button>
              )}
            </>
          )
        )}

        {showCatalog && !chosen && (
          <div className="catalog-fallback">
            <h3>Tìm trong danh mục</h3>
            {products ? (
              <ProductGrid products={products} onSelect={(p) => choose(p, 'manual')} autoFocus />
            ) : (
              <p className="muted">Đang tải danh mục...</p>
            )}
          </div>
        )}
      </section>
    </div>
  )
}
