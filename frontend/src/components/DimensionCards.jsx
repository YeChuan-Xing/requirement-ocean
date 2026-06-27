/**
 * DimensionCards - 右侧 5W1H+D 维度卡片概览
 * props: dimensions {dimensions:[{name,description,source_type,completeness_score,fields,questions}], missing_dimensions, overall_completeness, _meta:{new_dimensions, deepened_dimensions}}
 *        intent {domain_name, ...}
 */
const CANONICAL = [
  { key: 'Who', label: 'Who · 主体' },
  { key: 'What', label: 'What · 标准' },
  { key: 'When', label: 'When · 时效' },
  { key: 'Where', label: 'Where · 来源' },
  { key: 'Why', label: 'Why · 风险/动机' },
  { key: 'How', label: 'How · 方式' },
  { key: 'Decision', label: 'Decision · 决策' },
]

function matchDim(list, key) {
  if (!list) return null
  return (
    list.find(
      (d) =>
        d.name &&
        (d.name.startsWith(key + ' ') ||
          d.name.startsWith(key + '-') ||
          d.name.startsWith(key + '·') ||
          d.name.startsWith(key + ' —') ||
          d.name.startsWith(key + '：') ||
          d.name === key)
    ) || null
  )
}

function scoreColor(score) {
  if (score == null) return 'var(--text-muted)'
  if (score >= 0.8) return 'var(--success)'
  if (score >= 0.6) return 'var(--warning)'
  return 'var(--danger)'
}

/**
 * Determine dimension definition state:
 *   - 已定义 (defined): dimension exists in list AND completeness >= 0.6
 *   - 待定义 (pending):  dimension missing or completeness < 0.6
 */
function dimDefState(d, missingList) {
  if (!d) return 'pending'
  // also check if it's in the missing list
  if (missingList && missingList.some((m) => m && d.name && d.name.startsWith(m.split(' ')[0] || m))) {
    return 'pending'
  }
  const score = d.completeness_score
  if (score == null || score < 0.6) return 'pending'
  return 'defined'
}

/**
 * Compute count of defined / pending for the overview badge
 */
function countStates(list, missing) {
  let defined = 0
  let pending = 0
  CANONICAL.forEach((c) => {
    const d = matchDim(list, c.key)
    if (dimDefState(d, missing) === 'defined') defined++
    else pending++
  })
  return { defined, pending }
}

export default function DimensionCards({ dimensions, intent }) {
  const list = dimensions?.dimensions
  const overall = dimensions?.overall_completeness
  const missing = dimensions?.missing_dimensions || []
  const meta = dimensions?._meta

  const { defined, pending } = countStates(list, missing)

  // Build list of canonical labels still missing (for hint)
  const missingLabels = CANONICAL.filter((c) => {
    const d = matchDim(list, c.key)
    return !d || (missing && missing.some((m) => m && m.startsWith(c.key)))
  }).map((c) => c.label)

  return (
    <div className="panel">
      <div className="panel-title">
        信息维度
        {intent?.domain_name && (
          <span className="panel-sub">{intent.domain_name}</span>
        )}
      </div>

      {!dimensions && (
        <div className="panel-empty">
          进入维度展开阶段后，此处显示 5W1H+D 拆解结果。
        </div>
      )}

      {dimensions && (
        <>
          {/* 整体完整性 + 定义状态概览 */}
          <div className="dim-overview-row">
            {overall != null && (
              <span className="dim-overview-item">
                完整性&nbsp;
                <span
                  className="overall-score"
                  style={{ color: scoreColor(overall) }}
                >
                  {Math.round(overall * 100)}%
                </span>
              </span>
            )}
            <span className="dim-overview-item">
              <span className="dim-state-badge dim-state-defined">{defined}</span>
              <span className="dim-state-label">已定义</span>
              <span className="dim-state-divider">/</span>
              <span className="dim-state-badge dim-state-pending">{pending}</span>
              <span className="dim-state-label">待定义</span>
            </span>
          </div>

          <div className="dim-grid">
            {CANONICAL.map((c) => {
              const d = matchDim(list, c.key)
              const isMissing = missing.some(
                (m) => m && m.startsWith(c.key)
              )
              const state = dimDefState(d, missing)
              const isNew = meta?.new_dimensions?.some(
                (n) => n && n.startsWith(c.key)
              )
              const isDeepened = meta?.deepened_dimensions?.some(
                (n) => n && n.startsWith(c.key)
              )

              return (
                <div
                  key={c.key}
                  className={`dim-card ${
                    state === 'defined' ? 'dim-state-defined' : 'dim-state-pending'
                  } ${!d ? 'dim-empty' : ''} ${
                    isMissing ? 'dim-missing' : ''
                  }`}
                >
                  <div className="dim-card-head">
                    <span className="dim-card-label">
                      <span
                        className={`dim-dot ${state === 'defined' ? 'dot-defined' : 'dot-pending'}`}
                      />
                      {c.label}
                    </span>
                    {d && d.completeness_score != null && (
                      <span
                        className="dim-card-score"
                        style={{ color: scoreColor(d.completeness_score) }}
                      >
                        {Math.round(d.completeness_score * 100)}%
                      </span>
                    )}
                    {/* New / Deepened badges */}
                    {isNew && <span className="dim-chip-change dim-chip-new">新增</span>}
                    {isDeepened && <span className="dim-chip-change dim-chip-deepened">深化</span>}
                  </div>
                  {d ? (
                    <>
                      <div className="dim-card-desc">
                        {d.description || '—'}
                      </div>
                      <div className="dim-card-meta">
                        {d.source_type && (
                          <span className="chip chip-source">
                            {d.source_type}
                          </span>
                        )}
                        {d.fields && d.fields.length > 0 && (
                          <span className="chip chip-count">
                            {d.fields.length} 字段
                          </span>
                        )}
                      </div>
                    </>
                  ) : (
                    <div className="dim-card-desc dim-placeholder">
                      {isMissing ? '缺失，待补充' : '待展开'}
                    </div>
                  )}
                </div>
              )
            })}
          </div>

          {/* 缺口提示 */}
          {pending > 0 && missingLabels.length > 0 && (
            <div className="dim-missing-hint">
              还缺{' '}
              {missingLabels.map((label, i) => (
                <span key={label}>
                  {i > 0 && '、'}
                  <strong>{label}</strong>
                </span>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  )
}
