import { useState } from 'react'

/**
 * InputBox - 底部输入区
 * props: onSend(text), disabled
 */
export default function InputBox({ onSend, disabled }) {
  const [value, setValue] = useState('')

  const submit = () => {
    if (!value.trim() || disabled) return
    onSend(value)
    setValue('')
  }

  const onKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      submit()
    }
  }

  return (
    <div className="input-box">
      <textarea
        className="input-textarea"
        placeholder={
          disabled
            ? '正在处理中…'
            : '描述您的业务需求，Enter 发送 / Shift+Enter 换行'
        }
        value={value}
        onChange={(e) => setValue(e.target.value)}
        onKeyDown={onKeyDown}
        rows={2}
        disabled={disabled}
      />
      <button
        className="btn-primary"
        onClick={submit}
        disabled={disabled || !value.trim()}
      >
        发送
      </button>
    </div>
  )
}
