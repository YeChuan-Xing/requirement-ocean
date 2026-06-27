/**
 * ChatBubble - 单条消息气泡
 * props: message {role, content, followUps, missing, nextAction, error}
 */
export default function ChatBubble({ message }) {
  const isUser = message.role === 'user'
  return (
    <div className={`bubble-wrap ${isUser ? 'bubble-user' : 'bubble-ai'}`}>
      <div className="bubble-avatar">{isUser ? '我' : 'AI'}</div>
      <div className="bubble-body">
        <div className={`bubble ${message.error ? 'bubble-error' : ''}`}>
          {message.content}
        </div>

        {message.followUps && message.followUps.length > 0 && (
          <div className="bubble-extras">
            <div className="extras-title">需要补充：</div>
            <ul className="followups">
              {message.followUps.map((q, i) => (
                <li key={i}>{q}</li>
              ))}
            </ul>
          </div>
        )}

        {message.missing && message.missing.length > 0 && (
          <div className="bubble-extras">
            <div className="extras-title">缺失维度：</div>
            <div className="chip-row">
              {message.missing.map((m, i) => (
                <span className="chip chip-warn" key={i}>
                  {m}
                </span>
              ))}
            </div>
          </div>
        )}

        {message.nextAction && (
          <div className="next-action">→ {message.nextAction}</div>
        )}
      </div>
    </div>
  )
}
