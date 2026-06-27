import { useEffect, useRef, useState } from 'react'
import './App.css'
import StageBar from './components/StageBar.jsx'
import ChatArea from './components/ChatArea.jsx'
import InputBox from './components/InputBox.jsx'
import DimensionCards from './components/DimensionCards.jsx'
import ClosurePanel from './components/ClosurePanel.jsx'
import DocumentView from './components/DocumentView.jsx'
import SessionList from './components/SessionList.jsx'

// 后端地址。CORS 已全开，直连即可。
const API_BASE = 'http://localhost:8000'

// 阶段定义（顺序与 DialogStage 一致）
const STAGES = [
  { key: 'intent_understanding', label: '意图理解' },
  { key: 'dimension_expansion', label: '维度展开' },
  { key: 'closure_detection', label: '闭环检测' },
  { key: 'structured_output', label: '结构化输出' },
  { key: 'completed', label: '完成' },
]

export default function App() {
  const [sessionId, setSessionId] = useState('')
  const [stage, setStage] = useState('intent_understanding')
  const [messages, setMessages] = useState([])
  const [intent, setIntent] = useState(null)
  const [dimensions, setDimensions] = useState(null)
  const [closure, setClosure] = useState(null)
  const [flags, setFlags] = useState([])
  const [document, setDocument] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [seedStarting, setSeedStarting] = useState(false)
  const startedRef = useRef(false)

  // 启动会话
  useEffect(() => {
    if (startedRef.current) return
    startedRef.current = true
    ;(async () => {
      try {
        const res = await fetch(`${API_BASE}/api/dialog/start`, {
          method: 'POST',
        })
        if (!res.ok) throw new Error(`HTTP ${res.status}`)
        const data = await res.json()
        setSessionId(data.session_id)
        setStage(data.stage)
        setMessages([{ role: 'assistant', content: data.message }])
      } catch (e) {
        setError(`无法连接后端 (${API_BASE})：${e.message}`)
      }
    })()
  }, [])

  const handleResponse = (data) => {
    if (data.error) {
      setMessages((m) => [
        ...m,
        { role: 'assistant', content: `⚠️ ${data.error}`, error: true },
      ])
      return
    }
    if (data.stage) setStage(data.stage)
    if (data.intent) setIntent(data.intent)
    if (data.dimensions) setDimensions(data.dimensions)
    if (data.closure) setClosure(data.closure)
    if (data.flags) setFlags(data.flags)
    if (data.document) setDocument(data.document)

    setMessages((m) => [
      ...m,
      {
        role: 'assistant',
        content: data.message || '',
        followUps: data.follow_up_questions,
        missing: data.missing,
        nextAction: data.next_action,
      },
    ])
  }

  const sendMessage = async (text) => {
    const content = text.trim()
    if (!content || loading || !sessionId) return
    setMessages((m) => [...m, { role: 'user', content }])
    setLoading(true)
    setError(null)
    try {
      const res = await fetch(
        `${API_BASE}/api/dialog/${sessionId}/message`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ message: content }),
        }
      )
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      const data = await res.json()
      handleResponse(data)
    } catch (e) {
      setMessages((m) => [
        ...m,
        { role: 'assistant', content: `⚠️ 请求失败：${e.message}`, error: true },
      ])
    } finally {
      setLoading(false)
    }
  }

  // 通过示例场景启动对话
  const handleSeedScenario = async (scenarioName, initialText) => {
    setMessages([])
    setIntent(null)
    setDimensions(null)
    setClosure(null)
    setFlags([])
    setDocument('')
    setStage('intent_understanding')
    setError(null)
    setSeedStarting(true)
    try {
      // 1. Start new session
      const res = await fetch(`${API_BASE}/api/dialog/start`, { method: 'POST' })
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      const data = await res.json()
      const newSessionId = data.session_id

      // 2. Set session state
      setSessionId(newSessionId)
      setStage(data.stage)
      setMessages([
        { role: 'assistant', content: data.message },
        { role: 'user', content: initialText },
      ])

      // 3. Send the seed message immediately
      const msgRes = await fetch(`${API_BASE}/api/dialog/${newSessionId}/message`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: initialText }),
      })
      if (!msgRes.ok) throw new Error(`HTTP ${msgRes.status}`)
      const msgData = await msgRes.json()
      handleResponse(msgData)
    } catch (e) {
      setMessages((m) => [
        ...m,
        { role: 'assistant', content: `⚠️ 请求失败：${e.message}`, error: true },
      ])
    } finally {
      setSeedStarting(false)
    }
  }

  // 新建会话
  const handleNewSession = async () => {
    setMessages([])
    setIntent(null)
    setDimensions(null)
    setClosure(null)
    setFlags([])
    setDocument('')
    setStage('intent_understanding')
    setError(null)
    try {
      const res = await fetch(`${API_BASE}/api/dialog/start`, {
        method: 'POST',
      })
      const data = await res.json()
      setSessionId(data.session_id)
      setStage(data.stage)
      setMessages([{ role: 'assistant', content: data.message }])
    } catch (e) {
      setError(`无法连接后端：${e.message}`)
    }
  }

  // 恢复历史会话
  const handleRestoreSession = (data) => {
    setSessionId(data.session_id)
    setStage(data.stage || 'intent_understanding')
    // history 格式: [{role, content}, ...]
    const msgs = Array.isArray(data.history) ? data.history : []
    // 如果 history 为空，插入一条欢迎语
    if (msgs.length === 0) {
      msgs.unshift({ role: 'assistant', content: '已恢复会话，请继续。' })
    }
    setMessages(msgs)
    setIntent(data.intent_data || null)
    setDimensions(data.dimensions_data || null)
    setClosure(data.closure_result || null)
    setFlags(data.flags || [])
    setDocument(data.document || '')
    setError(null)
  }

  const stageIndex = STAGES.findIndex((s) => s.key === stage)

  return (
    <div className="app">
      <header className="app-header">
        <div className="brand">
          <span className="brand-logo">🜨</span>
          <div className="brand-text">
            <h1>InfoLoom</h1>
            <span className="brand-sub">基于 5W1H+D 框架的需求拆解助手</span>
          </div>
        </div>
        <div className="header-actions">
          {sessionId && (
            <span className="session-id">会话 {sessionId.slice(0, 8)}</span>
          )}
          <button className="btn-ghost" onClick={handleNewSession} title="开启新会话">
            新建会话
          </button>
        </div>
      </header>

      <StageBar stages={STAGES} currentIndex={stageIndex} />

      {error && <div className="banner-error">{error}</div>}

      <main className="app-main">
        <SessionList
          currentSessionId={sessionId}
          onRestore={handleRestoreSession}
          onNew={handleNewSession}
          onStartSeedScenario={handleSeedScenario}
        />
        <section className="chat-column">
          <ChatArea messages={messages} loading={loading} />
          <InputBox onSend={sendMessage} disabled={loading || !sessionId} />
        </section>

        <aside className="side-column">
          <DimensionCards dimensions={dimensions} intent={intent} />
          <ClosurePanel closure={closure} flags={flags} />
        </aside>
      </main>

      {document && (
        <section className="doc-section">
          <DocumentView document={document} />
        </section>
      )}
    </div>
  )
}
