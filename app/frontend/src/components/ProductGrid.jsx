import { useMemo, useState } from 'react'
import { matchesQuery, sortByName } from '../utils.js'

const SOURCE_LABEL = { grocery: 'Grocery Store', user: 'Món thêm' }

/**
 * Danh mục dạng lưới, có ô tìm theo tên (không phân biệt dấu), sắp theo tên như danh sách chọn ở quầy.
 * Dùng chung cho: màn hình Danh mục, tìm tay ở Quầy cân, khối "tìm thủ công" của Thử nghiệm
 * (hai điều kiện của user test dùng đúng một giao diện danh mục, so sánh mới công bằng).
 *
 * Props:
 *   products          danh sách món từ /api/products
 *   onSelect(p)       có thì mỗi thẻ là một nút bấm để chọn món
 *   onDelete(p)       có thì mỗi thẻ có nút Xoá (chỉ dùng khi không có onSelect)
 *   autoFocus         đặt con trỏ vào ô tìm ngay
 *   showDetails       hiện tên tiếng Anh, số ảnh mẫu, nguồn (màn hình Danh mục)
 */
export default function ProductGrid({ products, onSelect, onDelete, autoFocus = false, showDetails = false,
  emptyText = 'Chưa có món nào.' }) {
  const [query, setQuery] = useState('')
  const shown = useMemo(() => sortByName(products).filter((p) => matchesQuery(p, query)), [products, query])

  return (
    <div className="product-grid-wrap">
      <div className="search-row">
        <input
          type="search"
          className="input"
          placeholder="Tìm theo tên món (gõ không dấu cũng được)"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          autoFocus={autoFocus}
        />
        <span className="muted">{shown.length}/{products.length} món</span>
      </div>
      {shown.length === 0 && <p className="muted">{products.length ? 'Không có món khớp từ khoá.' : emptyText}</p>}
      <div className="product-grid">
        {shown.map((p) => {
          const body = (
            <>
              <img src={p.example_url} alt={p.name} loading="lazy" />
              <span className="product-name">{p.name}</span>
              {showDetails && (
                <span className="product-meta">
                  {p.prompt_name !== p.name && <span>CLIP: “{p.prompt_name}”</span>}
                  <span>{p.n_images} ảnh mẫu</span>
                  <span className={`badge ${p.source}`}>{SOURCE_LABEL[p.source] ?? p.source}</span>
                </span>
              )}
            </>
          )
          return onSelect ? (
            <button type="button" key={p.product_id} className="product-card selectable" onClick={() => onSelect(p)}
              data-product-id={p.product_id}>
              {body}
            </button>
          ) : (
            <div key={p.product_id} className="product-card" data-product-id={p.product_id}>
              {body}
              {onDelete && (
                <button type="button" className="btn danger small" onClick={() => onDelete(p)}>Xoá</button>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}
