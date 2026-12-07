import { useCallback, useEffect, useState } from 'react'
import { deleteProduct, listProducts } from '../api.js'
import Notice from '../components/Notice.jsx'
import ProductGrid from '../components/ProductGrid.jsx'

/** Màn hình Danh mục: xem các món đang có (ảnh mẫu, tên, số ảnh mẫu, nguồn), tìm và xoá món. */
export default function Catalog({ onChanged }) {
  const [products, setProducts] = useState(null)
  const [error, setError] = useState(null)
  const [message, setMessage] = useState('')

  const load = useCallback(async () => {
    try {
      setProducts(await listProducts())
      setError(null)
    } catch (e) {
      setError(e)
    }
  }, [])

  // Tải danh mục khi mở màn hình (sau đó gọi load() lại khi xoá món).
  useEffect(() => {
    let cancelled = false
    listProducts()
      .then((p) => !cancelled && setProducts(p))
      .catch((e) => !cancelled && setError(e))
    return () => {
      cancelled = true
    }
  }, [])

  async function handleDelete(product) {
    if (!window.confirm(`Xoá "${product.name}" khỏi danh mục? Ảnh mẫu của món cũng bị xoá.`)) return
    try {
      await deleteProduct(product.product_id)
      setMessage(`Đã xoá "${product.name}".`)
      await load()
      onChanged?.()
    } catch (e) {
      setError(e)
    }
  }

  const count = (source) => products?.filter((p) => p.source === source).length ?? 0

  return (
    <section className="panel">
      <h2>Danh mục</h2>
      {products && (
        <p className="muted">
          {products.length} món: {count('grocery')} món có sẵn từ Grocery Store, {count('user')} món thêm qua app.
        </p>
      )}
      {error && <Notice kind="error" onClose={() => setError(null)}>{error.message}</Notice>}
      {message && <Notice kind="success" onClose={() => setMessage('')}>{message}</Notice>}
      {products ? (
        <ProductGrid products={products} onDelete={handleDelete} showDetails
          emptyText="Danh mục trống. Thêm món ở màn hình Thêm món." />
      ) : (
        !error && <p className="muted">Đang tải...</p>
      )}
    </section>
  )
}
