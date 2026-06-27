/**
 * DocumentView - 结构化 Markdown 文档展示（简易渲染器）
 * props: document (markdown 字符串), requirementId (需求ID)
 */

function escapeHtml(s) {
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
}

// 行内：**bold**
function inline(s) {
  return escapeHtml(s).replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
}

function parseRow(line) {
  return line
    .trim()
    .replace(/^\||\|$/g, '')
    .split('|')
    .map((c) => c.trim())
}

function renderMarkdown(md) {
  if (!md) return ''
  const lines = md.replace(/\r\n/g, '\n').split('\n')
  const html = []
  let i = 0
  let listBuf = []

  const flushList = () => {
    if (listBuf.length) {
      html.push(
        '<ul>' + listBuf.map((l) => `<li>${inline(l)}</li>`).join('') + '</ul>'
      )
      listBuf = []
    }
  }

  while (i < lines.length) {
    const line = lines[i]

    // 表格：当前行 | 开头，下一行是分隔行
    if (
      line.trim().startsWith('|') &&
      lines[i + 1] &&
      /^\s*\|?[\s:|-]+\|?\s*$/.test(lines[i + 1]) &&
      lines[i + 1].includes('-')
    ) {
      flushList()
      const header = parseRow(line)
      const rows = []
      i += 2
      while (i < lines.length && lines[i].trim().startsWith('|')) {
        rows.push(parseRow(lines[i]))
        i++
      }
      html.push(
        '<table><thead><tr>' +
          header.map((c) => `<th>${inline(c)}</th>`).join('') +
          '</tr></thead><tbody>' +
          rows
            .map(
              (r) =>
                '<tr>' +
                r.map((c) => `<td>${inline(c)}</td>`).join('') +
                '</tr>'
            )
            .join('') +
          '</tbody></table>'
      )
      continue
    }

    // 标题
    const h = line.match(/^(#{1,3})\s+(.*)$/)
    if (h) {
      flushList()
      const level = h[1].length
      html.push(`<h${level}>${inline(h[2])}</h${level}>`)
      i++
      continue
    }

    // 列表项
    if (/^\s*[-*]\s+/.test(line)) {
      listBuf.push(line.replace(/^\s*[-*]\s+/, ''))
      i++
      continue
    }

    // 空行
    if (line.trim() === '') {
      flushList()
      i++
      continue
    }

    flushList()
    html.push(`<p>${inline(line)}</p>`)
    i++
  }
  flushList()
  return html.join('')
}

// 导出格式配置
const EXPORT_FORMATS = [
  { key: 'markdown', label: '导出 Markdown', filename: 'requirement.md' },
  { key: 'cursor_spec', label: '导出 Cursor Spec', filename: 'cursor-spec.md' },
  { key: 'github_issue', label: '导出 GitHub Issue', filename: 'github-issue.md' },
  { key: 'json', label: '导出 JSON', filename: 'requirement.json' },
]

async function handleExport(requirementId, format) {
  if (!requirementId) {
    alert('请先选择或保存需求')
    return
  }

  try {
    const response = await fetch(
      `/api/requirements/${requirementId}/export?format=${format}`
    )
    
    if (!response.ok) {
      throw new Error(`导出失败: ${response.statusText}`)
    }

    const content = await response.text()
    
    // 下载文件
    const blob = new Blob([content], { type: 'text/plain;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    const formatConfig = EXPORT_FORMATS.find(f => f.key === format)
    a.download = formatConfig ? formatConfig.filename : 'export.txt'
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
  } catch (error) {
    console.error('导出失败:', error)
    alert(`导出失败: ${error.message}`)
  }
}

export default function DocumentView({ document: doc, requirementId }) {
  return (
    <div className="panel doc-panel">
      <div className="panel-title">
        结构化需求文档
        <span className="panel-sub">Markdown</span>
      </div>
      
      {/* 导出按钮组 */}
      <div className="export-buttons" style={{
        marginBottom: '12px',
        display: 'flex',
        gap: '8px',
        flexWrap: 'wrap'
      }}>
        {EXPORT_FORMATS.map((format) => (
          <button
            key={format.key}
            onClick={() => handleExport(requirementId, format.key)}
            title={`导出为 ${format.label}`}
            style={{
              padding: '6px 12px',
              fontSize: '12px',
              cursor: 'pointer',
              backgroundColor: '#f0f0f0',
              border: '1px solid #ccc',
              borderRadius: '4px',
              transition: 'all 0.2s'
            }}
            onMouseEnter={(e) => {
              e.target.style.backgroundColor = '#e0e0e0'
            }}
            onMouseLeave={(e) => {
              e.target.style.backgroundColor = '#f0f0f0'
            }}
          >
            {format.label}
          </button>
        ))}
      </div>
      
      <div
        className="markdown-body"
        dangerouslySetInnerHTML={{ __html: renderMarkdown(doc) }}
      />
    </div>
  )
}
