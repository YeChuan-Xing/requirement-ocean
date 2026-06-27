import { useEffect, useState } from 'react'
import './SessionList.css'

const API_BASE = 'http://localhost:8000'

// stage 中文标签
const STAGE_LABELS = {
  intent_understanding: '意图理解',
  dimension_expansion: '维度展开',
  closure_detection: '闭环检测',
  structured_output: '结构化输出',
  completed: '已完成',
}

function formatTime(isoStr) {
  if (!isoStr) return ''
  try {
    const d = new Date(isoStr)
    const now = new Date()
    const diff = now - d
    if (diff < 60000) return '刚刚'
    if (diff < 3600000) return `${Math.floor(diff / 60000)} 分钟前`
    if (diff < 86400000) return `${Math.floor(diff / 3600000)} 小时前`
    return d.toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' })
  } catch {
    return ''
  }
}

function shortId(sessionId) {
  return sessionId ? sessionId.slice(0, 6).toUpperCase() : '??'
}

const SEED_SCENARIOS = [
  {
    name: '供应商准入',
    icon: '🏭',
    desc: '企业需建立供应商准入流程，进行资质审查与风险评估',
    initialText: '我们公司要建立供应商准入流程',
  },
  {
    name: '风控审批',
    icon: '🛡️',
    desc: '设计交易风控审批系统，进行实时风险评级与自动分流',
    initialText: '我需要设计一个风控审批系统',
  },
]

export default function SessionList({ currentSessionId, onRestore, onNew, onStartSeedScenario }) {
  const [sessions, setSessions] = useState([])
  const [loading, setLoading] = useState(true)
  const [collapsed, setCollapsed] = useState(false)
  const [restoringId, setRestoringId] = useState(null)

  // 加载会话列表
  const loadSessions = async () => {
    setLoading(true)
    try {
      const res = await fetch(`${API_BASE}/api/dialog/sessions`)
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      const data = await res.json()
      setSessions(Array.isArray(data) ? data : [])
    } catch (e) {
      console.error('加载会话列表失败', e)
      setSessions([])
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadSessions()
  }, [])

  // 恢复指定会话
  const handleRestore = async (sessionId) => {
    if (restoringId) return
    setRestoringId(sessionId)
    try {
      const res = await fetch(`${API_BASE}/api/dialog/${sessionId}/state`)
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      const data = await res.json()
      if (data.error) {
        console.error('会话恢复失败', data.error)
        return
      }
      onRestore(data)
    } catch (e) {
      console.error('会话恢复请求失败', e)
    } finally {
      setRestoringId(null)
    }
  }

  const stageClass = (stage) => {
    if (stage === 'completed') return 'done'
    if (stage === 'intent_understanding' || stage === 'dimension_expansion') return 'active'
    return ''
  }

  return (
    <aside className={`session-sidebar${collapsed ? ' collapsed' : ''}`}>
      {/* 头部 */}
      <div className="sidebar-head">
        {!collapsed && <span className="sidebar-title">历史会话</span>}
        <div className="sidebar-actions">
          {!collapsed && (
            <button className="btn-new-session" onClick={onNew} title="新建会话">
              + 新会话
            </button>
          )}
          <button
            className="btn-icon"
            onClick={() => setCollapsed((c) => !c)}
            title={collapsed ? '展开会话列表' : '收起会话列表'}
          >
            {collapsed ? '☰' : '◀'}
          </button>
        </div>
      </div>

      {/* 列表 */}
      {!collapsed && (
        <div className="sidebar-list">
          {/* 示例场景入口 */}
          <div className="seed-section">
            <div className="seed-title">📖 示例场景</div>
            <div className="seed-scenarios">
              {SEED_SCENARIOS.map((sc) => (
                <div
                  key={sc.name}
                  className="seed-card"
                  onClick={() => onStartSeedScenario(sc.name, sc.initialText)}
                  title={`体验完整流程：${sc.desc}`}
                >
                  <span className="seed-icon">{sc.icon}</span>
                  <div className="seed-info">
                    <div className="seed-name">{sc.name}</div>
                    <div className="seed-desc">{sc.desc}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* 分隔线 */}
          <div className="sidebar-divider"></div>

          <div className="sidebar-history-label">历史会话</div>

          {loading && (
            <div className="sidebar-loading">加载中…</div>
          )}

          {!loading && sessions.length === 0 && (
            <div className="sidebar-empty">
              暂无历史会话<br />开始对话后会自动保存
            </div>
          )}

          {!loading && sessions.map((s) => {
            const isActive = s.session_id === currentSessionId
            const isRestoring = restoringId === s.session_id
            return (
              <div
                key={s.session_id}
                className={`session-item${isActive ? ' active' : ''}`}
                onClick={() => !isRestoring && handleRestore(s.session_id)}
                title={isRestoring ? '恢复中…' : `会话 ${s.session_id}\n最后更新：${formatTime(s.updated_at)}`}
              >
                <div className="session-icon">
                  {isRestoring ? '⏳' : isActive ? '✓' : '💬'}
                </div>
                <div className="session-info">
                  <div className="session-id-short">{shortId(s.session_id)}</div>
                  <div className="session-meta">{formatTime(s.updated_at)}</div>
                  <span className={`session-stage-badge ${stageClass(s.stage)}`}>
                    {STAGE_LABELS[s.stage] || s.stage || '未知'}
                  </span>
                </div>
              </div>
            )
          })}
        </div>
      )}
    </aside>
  )
}
