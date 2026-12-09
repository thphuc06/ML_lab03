import { useEffect, useRef, useState } from 'react'

/**
 * Lấy ảnh đầu vào: chụp từ webcam, hoặc tải file ảnh có sẵn trên máy (ví dụ ảnh chụp bằng điện thoại rồi chép sang).
 *
 * Props:
 *   onCapture(blobs)  gọi với mảng Blob/File: một ảnh khi bấm Chụp, một hoặc nhiều ảnh khi tải file
 *   multiple          cho chọn nhiều file một lần (màn hình Thêm món)
 *   disabled          khoá các nút (đang xử lý)
 *   captureLabel      chữ trên nút chụp
 *
 * Trình duyệt chỉ cho mở camera ở http://localhost hoặc https. Không mở được thì vẫn dùng nút "Tải ảnh".
 */
export default function CameraCapture({ onCapture, multiple = false, disabled = false, captureLabel = 'Chụp' }) {
  const videoRef = useRef(null)
  const fileRef = useRef(null)
  const [cameraOn, setCameraOn] = useState(true)
  const [ready, setReady] = useState(false)     // video đã có khung hình, chụp được
  const [cameraError, setCameraError] = useState('')
  // Trình duyệt không có API camera (địa chỉ không phải localhost/https): biết ngay lúc render, không cần effect.
  const unsupported = !navigator.mediaDevices?.getUserMedia
  const error = unsupported
    ? 'Trình duyệt không cho mở camera ở địa chỉ này (cần localhost hoặc https). Dùng nút "Tải ảnh".'
    : cameraError

  // Bật/tắt camera. Tắt camera (rời màn hình hoặc bấm Tắt) thì dừng luôn luồng video để đèn camera tắt.
  useEffect(() => {
    if (!cameraOn || unsupported) return undefined
    let stream = null
    let cancelled = false
    navigator.mediaDevices
      .getUserMedia({ video: { facingMode: 'environment', width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false })
      .then((s) => {
        if (cancelled) {
          s.getTracks().forEach((t) => t.stop())
          return
        }
        stream = s
        videoRef.current.srcObject = s
        setCameraError('')
      })
      .catch((err) => {
        if (!cancelled) setCameraError(`Không mở được camera (${err.name}). Dùng nút "Tải ảnh".`)
      })
    return () => {
      cancelled = true
      stream?.getTracks().forEach((t) => t.stop())
      setReady(false)
    }
  }, [cameraOn, unsupported])

  /** Lấy khung hình hiện tại của video, lưu thành JPEG. */
  function capture() {
    const video = videoRef.current
    const canvas = document.createElement('canvas')
    canvas.width = video.videoWidth
    canvas.height = video.videoHeight
    canvas.getContext('2d').drawImage(video, 0, 0)
    canvas.toBlob((blob) => blob && onCapture([blob]), 'image/jpeg', 0.92)
  }

  function handleFiles(event) {
    const files = Array.from(event.target.files || []).filter((f) => f.type.startsWith('image/'))
    event.target.value = '' // để chọn lại đúng file đó lần sau vẫn nhận
    if (files.length) onCapture(files)
  }

  return (
    <div className="camera">
      {cameraOn && !error && (
        <video
          ref={videoRef}
          className="camera-video"
          autoPlay
          playsInline
          muted
          onLoadedData={() => setReady(true)}
        />
      )}
      {(!cameraOn || error) && (
        <div className="camera-placeholder">{error || 'Camera đang tắt.'}</div>
      )}
      <div className="camera-actions">
        <button type="button" className="btn primary" onClick={capture} disabled={disabled || !cameraOn || !ready || !!error}>
          {captureLabel}
        </button>
        <button type="button" className="btn" onClick={() => fileRef.current.click()} disabled={disabled}>
          Tải ảnh{multiple ? ' (chọn nhiều)' : ''}
        </button>
        <button type="button" className="btn ghost" onClick={() => setCameraOn((on) => !on)} disabled={disabled}>
          {cameraOn ? 'Tắt camera' : 'Bật camera'}
        </button>
        <input ref={fileRef} type="file" accept="image/*" multiple={multiple} hidden onChange={handleFiles} />
      </div>
    </div>
  )
}
