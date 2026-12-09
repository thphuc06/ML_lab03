import { useEffect, useRef, useState } from 'react'
import { fetchBlob, getStudyPlan, listProducts, logStudy, predict } from '../api.js'
import Notice from '../components/Notice.jsx'
import ProductGrid from '../components/ProductGrid.jsx'
import SuggestionList from '../components/SuggestionList.jsx'
import { formatMs, median, nextParticipantId } from '../utils.js'

// Hai điều kiện của user test (user_study/protocol.md):
//   manual: tìm món trong danh mục đầy đủ (cách làm hiện nay ở quầy cân)
//   top3  : chọn trong 3 gợi ý của app, không có thì mở danh mục
const MODE_LABEL = { manual: 'Tìm thủ công trong danh mục', top3: 'Chọn trong gợi ý của app' }
const MODE_HELP = {
  manual: 'Mỗi lượt hiện một ảnh. Tìm món đó trong danh mục (có ô tìm theo tên) rồi bấm chọn.',
  top3: 'Mỗi lượt hiện một ảnh và 3 gợi ý của app. Bấm gợi ý đúng; nếu không có, mở danh mục và tìm.',
}
const PARTICIPANT_RE = /^P\d{2,3}$/

/**
 * Màn hình Thử nghiệm cho user test của TV5. Kế hoạch lượt thử (ảnh test, thứ tự hai khối, đối trọng giữa
 * người thử) do backend lập (app/backend/study.py); màn hình này chỉ hiện ảnh, bấm giờ và ghi log.
 *
 * Đo thời gian: từ lúc ảnh hiện lên màn hình (sự kiện onLoad của ảnh) tới lúc người thử bấm chọn món.
 * Cách đo giống hệt nhau ở hai điều kiện. Ở khối top3, gợi ý được tính sau khi ảnh hiện, nên thời gian
 * chờ model cũng nằm trong số đo (công bằng với cách làm thủ công).
 * Người thử không được báo đúng/sai trong lúc làm, để không học dần qua các lượt.
 *
 * Props: onLockNav(bool) khoá các tab khác khi đang làm, để người thử không thoát nhầm giữa chừng.
 */
export default function Study({ onLockNav }) {
  const [phase, setPhase] = useState('setup')          // setup -> intro (trước mỗi khối) -> trial -> done
  const [participantId, setParticipantId] = useState('P01')
  const [nPerMode, setNPerMode] = useState(50)          // số ảnh mỗi khối của buổi user test thật (TV5)
  const [plan, setPlan] = useState(null)
  const [products, setProducts] = useState([])
  const [index, setIndex] = useState(0)                 // lượt hiện tại trong plan.trials
  const [records, setRecords] = useState([])            // [{mode, correct, elapsed_ms}] để tóm tắt cuối buổi
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    onLockNav?.(phase === 'intro' || phase === 'trial')
    return () => onLockNav?.(false)
  }, [phase, onLockNav])

  async function start(event) {
    event.preventDefault()
    setError(null)
    if (!PARTICIPANT_RE.test(participantId)) return setError(new Error('Mã người thử có dạng P01, P02, ...'))
    setBusy(true)
    try {
      const [p, prods] = await Promise.all([getStudyPlan(participantId, nPerMode), listProducts()])
      // Mã này đã có lượt trong log (buổi trước bị ngắt): chỉ làm tiếp các lượt còn lại, không làm lại
      // (làm lại thì log bị trùng trial_id, và người thử đã thấy ảnh nên thời gian bị lệch).
      const logged = new Set(p.logged_trial_ids)
      const start = p.trials.findIndex((t) => !logged.has(t.trial_id))
      if (logged.size) {
        if (start === -1) {
          setError(new Error(`Mã ${p.participant_id} đã làm đủ ${p.trials.length} lượt. Dùng mã khác.`))
          return
        }
        if (!window.confirm(`Mã ${p.participant_id} đã có ${logged.size} lượt trong log. `
          + 'OK: làm tiếp các lượt còn lại. Huỷ: quay lại để nhập mã khác.')) return
      }
      setPlan(p)
      setProducts(prods)
      setRecords([])
      setIndex(start)
      setPhase('intro')
    } catch (e) {
      setError(e)
    } finally {
      setBusy(false)
    }
  }

  /** Ghi một lượt chọn rồi sang lượt sau (hoặc màn hình giới thiệu khối sau, hoặc kết thúc). */
  async function handleChoose(trial, chosenId, elapsedMs) {
    await logStudy({
      participant_id: plan.participant_id,
      trial_id: trial.trial_id,
      mode: trial.mode,
      target_id: trial.target_id,
      chosen_id: chosenId,
      elapsed_ms: elapsedMs,
    })
    setRecords((r) => [...r, { mode: trial.mode, correct: chosenId === trial.target_id, elapsed_ms: elapsedMs }])
    const next = index + 1
    if (next >= plan.trials.length) {
      setPhase('done')
      return
    }
    if (plan.trials[next].block !== trial.block) setPhase('intro')
    setIndex(next)
  }

  function cancel() {
    if (!window.confirm('Dừng buổi thử? Các lượt đã làm vẫn được ghi trong log.')) return
    setPhase('setup')
  }

  function nextParticipant() {
    setParticipantId(nextParticipantId(plan.participant_id))
    setPlan(null)
    setPhase('setup')
  }

  if (phase === 'setup') {
    return (
      <section className="panel narrow">
        <h2>Thử nghiệm (user test)</h2>
        <p className="muted">
          Người điều phối nhập mã người thử rồi đưa máy cho người thử. Mỗi người làm hai khối: tìm thủ công và
          chọn trong gợi ý; mã lẻ làm khối thủ công trước, mã chẵn làm khối gợi ý trước. App tự bấm giờ và ghi log
          vào <code>user_study/responses/&lt;mã&gt;.csv</code>. Không thêm hay xoá món trong lúc đang thử nghiệm.
        </p>
        <form className="form" onSubmit={start}>
          <label>
            Mã người thử (ẩn danh)
            <input className="input" value={participantId} onChange={(e) => setParticipantId(e.target.value.toUpperCase())}
              placeholder="P01" />
          </label>
          <label>
            Số ảnh mỗi khối
            <input className="input" type="number" min={1} max={50} value={nPerMode}
              onChange={(e) => setNPerMode(Number(e.target.value))} />
          </label>
          <button type="submit" className="btn primary" disabled={busy}>{busy ? 'Đang chuẩn bị...' : 'Bắt đầu'}</button>
        </form>
        {error && <Notice kind="error" onClose={() => setError(null)}>{error.message}</Notice>}
      </section>
    )
  }

  if (phase === 'done') {
    return (
      <section className="panel narrow">
        <h2>Xong. Cảm ơn bạn!</h2>
        <p className="muted">Tóm tắt cho người điều phối ({plan.participant_id}); log đầy đủ nằm trong file CSV.</p>
        <table className="table">
          <thead><tr><th>Điều kiện</th><th>Số lượt</th><th>Chọn đúng</th><th>Thời gian trung vị</th></tr></thead>
          <tbody>
            {plan.order.map((mode) => {
              const rows = records.filter((r) => r.mode === mode)
              const correct = rows.filter((r) => r.correct).length
              return (
                <tr key={mode}>
                  <td>{MODE_LABEL[mode]}</td>
                  <td>{rows.length}</td>
                  <td>{rows.length ? `${correct}/${rows.length}` : '-'}</td>
                  <td>{rows.length ? formatMs(median(rows.map((r) => r.elapsed_ms))) : '-'}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
        <button type="button" className="btn primary" onClick={nextParticipant}>Người thử tiếp theo</button>
      </section>
    )
  }

  const trial = plan.trials[index]
  const blockTrials = plan.trials.filter((t) => t.block === trial.block)
  const position = blockTrials.findIndex((t) => t.trial_id === trial.trial_id) + 1

  if (phase === 'intro') {
    return (
      <section className="panel narrow">
        <h2>Khối {trial.block + 1}/2: {MODE_LABEL[trial.mode]}</h2>
        <p>{MODE_HELP[trial.mode]}</p>
        <p className="muted">{blockTrials.length} ảnh. Làm nhanh nhưng chính xác; đồng hồ chạy khi ảnh hiện lên.</p>
        <div className="row">
          <button type="button" className="btn primary" onClick={() => setPhase('trial')}>Sẵn sàng</button>
          <button type="button" className="btn ghost" onClick={cancel}>Dừng buổi thử</button>
        </div>
      </section>
    )
  }

  return (
    <section className="panel">
      <div className="trial-header">
        <span>{plan.participant_id} · Khối {trial.block + 1}/2: {MODE_LABEL[trial.mode]}</span>
        <span>Ảnh {position}/{blockTrials.length}</span>
      </div>
      {/* key: mỗi lượt là một component mới (ảnh, đồng hồ, ô tìm kiếm đều làm lại từ đầu) */}
      <StudyTrial key={trial.trial_id} trial={trial} products={products}
        onChoose={(chosenId, elapsedMs) => handleChoose(trial, chosenId, elapsedMs)} />
    </section>
  )
}

/** Một lượt thử: tải ảnh, bấm giờ khi ảnh hiện, (khối top3) lấy gợi ý, ghi lựa chọn. */
function StudyTrial({ trial, products, onChoose }) {
  const [image, setImage] = useState(null)              // {blob, url}
  const [suggest, setSuggest] = useState(null)          // kết quả /api/predict (khối top3)
  const [showCatalog, setShowCatalog] = useState(trial.mode === 'manual')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)
  const [choice, setChoice] = useState(null)   // {chosenId, elapsedMs} của lần bấm đầu (để hiện nút "Ghi lại")
  const startRef = useRef(null)      // performance.now() lúc ảnh hiện lên
  const choiceRef = useRef(null)     // như `choice`, nhưng đọc được ngay trong cùng lần bấm (state cập nhật trễ)
  const savingRef = useRef(false)    // chặn bấm đúp: state `saving` cập nhật trễ nên hai lần bấm sát nhau vẫn lọt

  // Tải ảnh về trước rồi mới hiện, để thời gian tải mạng không bị tính vào thời gian của người thử.
  useEffect(() => {
    let url = null
    let cancelled = false
    fetchBlob(trial.image_url)
      .then((blob) => {
        if (cancelled) return
        url = URL.createObjectURL(blob)
        setImage({ blob, url })
      })
      .catch((e) => !cancelled && setError(e))
    return () => {
      cancelled = true
      if (url) URL.revokeObjectURL(url)
    }
  }, [trial.image_url])

  /**
   * Khối top3: lấy gợi ý cho ảnh đang hiện. Lỗi (ví dụ mất kết nối backend) thì mở sẵn danh mục để người thử
   * vẫn chọn được, như khi app "không chắc", và cho bấm "Lấy lại gợi ý". Đồng hồ không dừng trong lúc này.
   */
  function requestSuggestions() {
    setError(null)
    predict(image.blob, 3)
      .then((r) => {
        setSuggest(r)
        if (r.uncertain) setShowCatalog(true) // giống Quầy cân: không chắc thì mở sẵn danh mục
      })
      .catch((e) => {
        setError(e)
        setShowCatalog(true)
      })
  }

  function handleImageShown() {
    startRef.current = performance.now()
    if (trial.mode === 'top3') requestSuggestions()
  }

  async function choose(productId) {
    if (startRef.current === null || savingRef.current) return
    savingRef.current = true
    if (!choiceRef.current) {
      choiceRef.current = { chosenId: productId, elapsedMs: performance.now() - startRef.current }
      setChoice(choiceRef.current)
    }
    setSaving(true)
    setError(null)
    try {
      await onChoose(choiceRef.current.chosenId, choiceRef.current.elapsedMs)
    } catch (e) {
      setError(e)       // ghi log lỗi: giữ nguyên lựa chọn và thời gian, cho bấm "Ghi lại"
      setSaving(false)
      savingRef.current = false
    }
  }

  return (
    <div className="trial">
      <div className="trial-image">
        {image ? <img src={image.url} alt="Món cần nhận diện" onLoad={handleImageShown} /> : <p className="muted">Đang tải ảnh...</p>}
      </div>
      <div className="trial-answer">
        {error && (
          <Notice kind="error">
            {error.message}
            {choice && (
              <div className="notice-actions">
                <button type="button" className="btn small" onClick={() => choose(choice.chosenId)}>Ghi lại</button>
              </div>
            )}
            {!choice && trial.mode === 'top3' && image && !suggest && (
              <div className="notice-actions">
                <button type="button" className="btn small" onClick={requestSuggestions}>Lấy lại gợi ý</button>
              </div>
            )}
          </Notice>
        )}
        {trial.mode === 'top3' && !suggest && image && !error && <p className="muted">Đang lấy gợi ý...</p>}
        {trial.mode === 'top3' && suggest && (
          <>
            {suggest.uncertain && <Notice kind="warning">App không chắc: kiểm tra kỹ hoặc tìm trong danh mục.</Notice>}
            <SuggestionList suggestions={suggest.top_k} onSelect={(s) => choose(s.product_id)} disabled={saving} />
            {!showCatalog && (
              <button type="button" className="btn" onClick={() => setShowCatalog(true)}>Không có trong gợi ý: mở danh mục</button>
            )}
          </>
        )}
        {showCatalog && image && (
          <ProductGrid products={products} onSelect={(p) => choose(p.product_id)} autoFocus={trial.mode === 'manual'} />
        )}
        {saving && !error && <p className="muted">Đang ghi...</p>}
      </div>
    </div>
  )
}
