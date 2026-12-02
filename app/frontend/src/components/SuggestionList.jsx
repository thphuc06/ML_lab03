import { formatPercent } from '../utils.js'

/**
 * Top-k gợi ý của app: ảnh mẫu, tên món, độ tin cậy (xác suất softmax của Tip-Adapter).
 * Bấm một gợi ý để chọn. Dùng ở Quầy cân và khối "gợi ý top-3" của Thử nghiệm.
 */
export default function SuggestionList({ suggestions, onSelect, disabled = false, showScore = true }) {
  return (
    <ol className="suggestions">
      {suggestions.map((s, i) => (
        <li key={s.product_id}>
          <button type="button" className="suggestion" onClick={() => onSelect(s)} disabled={disabled}
            data-product-id={s.product_id}>
            <span className="rank">{i + 1}</span>
            <img src={s.example_url} alt={s.name} />
            <span className="suggestion-name">{s.name}</span>
            {showScore && (
              <span className="score">
                <span className="score-bar"><span style={{ width: formatPercent(s.score) }} /></span>
                {formatPercent(s.score)}
              </span>
            )}
          </button>
        </li>
      ))}
    </ol>
  )
}
