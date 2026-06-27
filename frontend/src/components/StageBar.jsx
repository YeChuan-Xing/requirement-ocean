/**
 * StageBar - 顶部阶段进度条
 * props: stages[{key,label}], currentIndex
 */
export default function StageBar({ stages, currentIndex }) {
  return (
    <div className="stage-bar">
      {stages.map((s, i) => {
        const state =
          i < currentIndex ? 'done' : i === currentIndex ? 'active' : 'pending'
        return (
          <div key={s.key} className={`stage-item stage-${state}`}>
            <div className="stage-dot">
              {state === 'done' ? '✓' : i + 1}
            </div>
            <div className="stage-label">{s.label}</div>
            {i < stages.length - 1 && (
              <div className={`stage-connector ${state}`} />
            )}
          </div>
        )
      })}
    </div>
  )
}
