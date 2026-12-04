/** Hộp thông báo: kind = "info" | "success" | "warning" | "error". Có onClose thì hiện nút đóng. */
export default function Notice({ kind = 'info', children, onClose }) {
  return (
    <div className={`notice ${kind}`} role={kind === 'error' ? 'alert' : 'status'}>
      <div className="notice-body">{children}</div>
      {onClose && (
        <button type="button" className="notice-close" onClick={onClose} aria-label="Đóng">×</button>
      )}
    </div>
  )
}
