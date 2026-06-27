import { useEffect, useRef } from 'react'
import ChatBubble from './ChatBubble.jsx'

/**
 * ChatArea - 对话消息列表
 * props: messages[], loading
 */
export default function ChatArea({ messages, loading }) {
  const endRef = useRef(null)

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  return (
    <div className="chat-area">
      <div className="chat-scroll">
        {messages.length === 0 && !loading && (
          <div className="chat-empty">正在连接需求拆解助手…</div>
        )}
        {messages.map((m, i) => (
          <ChatBubble key={i} message={m} />
        ))}
        {loading && (
          <div className="bubble-wrap bubble-ai">
            <div className="bubble-avatar">AI</div>
            <div className="bubble bubble-typing">
              <span className="dot" />
              <span className="dot" />
              <span className="dot" />
            </div>
          </div>
        )}
        <div ref={endRef} />
      </div>
    </div>
  )
}
