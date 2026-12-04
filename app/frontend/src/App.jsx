import { useCallback, useEffect, useState } from 'react'
import { API_URL, getHealth } from './api.js'
import Notice from './components/Notice.jsx'
import AddProduct from './screens/AddProduct.jsx'
import Catalog from './screens/Catalog.jsx'
import Checkout from './screens/Checkout.jsx'
import Study from './screens/Study.jsx'

// Bốn màn hình của app (app/README.md, mục "Chức năng").
const TABS = [
  { id: 'checkout', label: 'Quầy cân' },
  { id: 'add', label: 'Thêm món' },
  { id: 'catalog', label: 'Danh mục' },
  { id: 'study', label: 'Thử nghiệm' },
]

export default function App() {
  const [tab, setTab] = useState('checkout')
  const [health, setHealth] = useState(null)       // /api/health: backbone, device, số món, ngưỡng, K
  const [healthError, setHealthError] = useState(null)
  const [navLocked, setNavLocked] = useState(false) // khoá chuyển tab khi đang chạy user test

  const refreshHealth = useCallback(async () => {
    try {
      setHealth(await getHealth())
      setHealthError(null)
    } catch (e) {
      setHealthError(e)
    }
  }, [])

  // Lần đầu mở app: hỏi trạng thái backend (sau đó gọi refreshHealth khi danh mục đổi).
  useEffect(() => {
    let cancelled = false
    getHealth()
      .then((h) => !cancelled && setHealth(h))
      .catch((e) => !cancelled && setHealthError(e))
    return () => {
      cancelled = true
    }
  }, [])

  return (
    <div className="app">
      <header className="app-header">
        <div className="brand">
          <h1>Gợi ý mã hàng rau củ quả</h1>
          <span className="muted small">Tip-Adapter trên CLIP: thêm món chỉ cần vài ảnh, không train lại</span>
        </div>
        {health && (
          <div className="status" data-testid="status">
            <span>{health.backbone} · {health.device.toUpperCase()}</span>
            <span>{health.n_products} món · {health.n_keys} ảnh mẫu</span>
            <span>Ngưỡng "không chắc": {health.threshold.toFixed(2)}</span>
          </div>
        )}
      </header>

      <nav className="tabs">
        {TABS.map((t) => (
          <button key={t.id} type="button" className={`tab ${tab === t.id ? 'active' : ''}`}
            onClick={() => setTab(t.id)} disabled={navLocked && tab !== t.id}>
            {t.label}
          </button>
        ))}
      </nav>

      <main>
        {healthError && (
          <Notice kind="error">
            {healthError.message} (backend: {API_URL})
            <div className="notice-actions">
              <button type="button" className="btn small" onClick={refreshHealth}>Thử lại</button>
            </div>
          </Notice>
        )}
        {tab === 'checkout' && <Checkout onGoAdd={() => setTab('add')} />}
        {tab === 'add' && (
          <AddProduct maxImages={health?.shots ?? 16} onAdded={refreshHealth} onGoCheckout={() => setTab('checkout')} />
        )}
        {tab === 'catalog' && <Catalog onChanged={refreshHealth} />}
        {tab === 'study' && <Study onLockNav={setNavLocked} />}
      </main>
    </div>
  )
}
