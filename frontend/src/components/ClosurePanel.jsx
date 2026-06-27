/**
 * ClosurePanel - 闭环检测面板
 * props: closure {completeness_score, checked_at, ...}, flags[{code,message,affected_entities}]
 */
const FLAG_CODE_LABEL = {
  DECISION_WITHOUT_INFO: '决策缺信息',
  INFO_WITHOUT_SOURCE: '信息缺来源',
  ACTION_WITHOUT_DECISION: '动作缺决策',
  FEEDBACK_LOOP_BREAK: '反馈断裂',
  ORPHAN_INFO: '孤立信息',
}

function scoreColor(score) {
  if (score >= 0.85) return 'var(--success)'
  if (score >= 0.6) return 'var(--warning)'
  return 'var(--danger)'
}

export default function ClosurePanel({ closure, flags }) {
  const score = closure?.completeness_score ?? null
  const hasData = closure || (flags && flags.length > 0)

  return (
    <div className="panel">
      <div className="panel-title">闭环检测</div>

      {!hasData && (
        <div className="panel-empty">进入闭环检测阶段后，此处显示评分与缺口。</div>
      )}

      {hasData && (
        <>
          {score !== null && (
            <div className="score-block">
              <div className="score-head">
                <span>完整性评分</span>
                <span
                  className="score-value"
                  style={{ color: scoreColor(score) }}
                >
                  {Math.round(score * 100)}%
                </span>
              </div>
              <div className="score-track">
                <div
                  className="score-fill"
                  style={{
                    width: `${Math.round(score * 100)}%`,
                    background: scoreColor(score),
                  }}
                />
              </div>
              <div className="score-threshold">
                达标阈值 85%{score >= 0.85 ? ' · 已达标' : ' · 未达标'}
              </div>
            </div>
          )}

          {flags && flags.length > 0 ? (
            <div className="flags-list">
              {flags.map((f, i) => (
                <div className="flag-item" key={i}>
                  <div className="flag-code">
                    {FLAG_CODE_LABEL[f.code] || f.code}
                  </div>
                  <div className="flag-message">{f.message}</div>
                  {f.affected_entities && f.affected_entities.length > 0 && (
                    <div className="flag-entities">
                      影响：{f.affected_entities.join('、')}
                    </div>
                  )}
                </div>
              ))}
            </div>
          ) : (
            score !== null && (
              <div className="flags-empty">暂无闭环缺口 🎉</div>
            )
          )}
        </>
      )}
    </div>
  )
}
