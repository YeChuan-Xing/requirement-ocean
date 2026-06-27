# InfoLoom

> **需求工程的操作系统** — 从"功能清单"到"信息采集器"，重新定义软件需求的质量标准。

[![Node](https://img.shields.io/badge/Node-22+-green.svg)](https://nodejs.org)
[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18+-61DAFB.svg)](https://react.dev)

---

## 为什么需要 InfoLoom？

传统需求工程的核心问题是：**软件被理解为"功能的集合"，需求质量的标准是"功能是否完整"。**

但这个范式从根本上错了。

> **软件不是功能集合。软件是物理世界的信息采集器。**

它的唯一目的是：采集足够的信息，支撑一个智能决策，然后驱动行动，改变物理世界。

```
物理世界
   │  信息采集（软件）
   ▼
 信息 ──→ 决策 ──→ 行动 ──→ 物理世界
             │
             └──── 反馈闭环 ────┘
```

按照这个范式，需求质量的标准不是"功能完不完整"，而是：

> **信息是否完备？** — 采集到的信息，是否足以支撑目标决策？

这就是 InfoLoom 的核心理念：**从"功能完整性"到"信息完备性"的范式转换。**

---

## 范式对比

| 维度 | 传统需求工程 | InfoLoom |
|------|-------------|----------|
| 软件是什么 | 功能集合 | 信息采集器 |
| 需求单位 | 用户故事 / 功能点 | 信息采集维度 |
| 质量标准 | 功能覆盖率 | 信息完备性 |
| 闭环检测 | 用户路径覆盖 | 信息链是否闭环 |
| 需求遗漏 | 漏了某个按钮 | 漏了某个决策依赖的信息 |
| 最终目的 | 让用户完成操作 | 让系统做出可解释的决策 |

---

## 关键创新：闭环检测算法

InfoLoom 的核心算法不是"检查需求格式是否规范"，而是**检测信息链的结构性缺口**：

```
决策节点：供应商准入
  ├── 依赖信息维度：主体属性 ✅（有采集点）
  ├── 依赖信息维度：风险信号 ✅（有采集点）
  ├── 依赖信息维度：行业规则 ✅（有采集点）
  └── 依赖信息维度：价格信息 ❌（未定义 → 闭环缺口！）
```

检测到缺口后，系统会主动建议补充，而不是等你评审时才发现。

**5 类结构性缺口检测：**
- 决策节点缺少信息维度
- 信息维度未定义数据来源
- 操作没有决策依据
- 决策结果无反馈回写
- 采集的信息未被任何决策使用

---

## 当前状态：MVP 已跑通 ✅

Phase 0（MVP）已完成实施，核心链路验证通过：

```
用户输入模糊想法
    │
    ▼
┌─────────────────────────────────────┐
│  多轮对话 4 阶段（LLM 驱动）          │
│                                     │
│  1. 意图理解                         │
│  2. 维度展开（5W1H+D）               │
│  3. 闭环检测（5 条规则）              │
│  4. 结构化输出                        │
└─────────────────────────────────────┘
    │
    ▼
结构化需求文档（Markdown）
    +
闭环建议 / 通知（信息完备性报告）
```

**技术栈：**
- 后端：FastAPI + DeepSeek API + PostgreSQL（会话持久化）
- 前端：React + Vite（Web 聊天界面）
- 领域实体：JSON 文件存储（符合 PRD）

---

## 演进路线

```
MVP              V1                V2
信息层地基    →   决策建模引入    →   决策执行闭环
建议 / 通知        建议升级为           决策真正能跑
（软辅助）         依赖图检测           + 反馈回流
                   决策 = 一等公民
```

- **MVP（当前）**：多轮对话 + 信息维度展开 + 闭环建议，验证"信息完备性"范式是否有价值
- **V1**：Decision 从占位变为真实实体，闭环检测升级为依赖图遍历，需求库支持跨项目复用
- **V2**：决策真正执行并回流，闭合"信息采集→决策→行动→反馈"的物理世界闭环

详细演进路线见 [`docs/00-roadmap/产品演进总纲.md`](docs/00-roadmap/产品演进总纲.md)

---

## 快速启动

### 后端

```bash
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

环境变量（`.env`）：
```
DEEPSEEK_API_KEY=your_key_here
DEEPSEEK_MODEL=deepseek-v4-flash
DATABASE_URL=postgresql://postgres:xiyanchuan@localhost:5432/infoloom
```

### 前端

```bash
cd frontend
npm install
npm run dev
```

访问 http://localhost:3000 开始对话。

---

## 项目结构

```
requirement-ocean/
├── backend/                # FastAPI 后端
│   └── app/
│       ├── services/       # 核心引擎（对话/拆解/闭环检测/文档生成）
│       ├── routes/         # API 路由
│       ├── schemas.py     # Pydantic 模型
│       └── database/      # PostgreSQL 持久化
├── frontend/              # React 前端（Vite）
│   └── src/
│       └── components/    # 聊天界面组件
├── docs/                  # 产品设计文档
│   ├── 00-roadmap/       # 产品演进总纲（先读这篇）
│   ├── 01-methodology-research/
│   ├── 02-product-design/
│   └── 03-mvp/
└── data/                  # 领域实体 JSON 存储（git ignored）
```

---

## 文档导航

| 文档 | 说明 |
|------|------|
| [`docs/00-roadmap/产品演进总纲.md`](docs/00-roadmap/产品演进总纲.md) | **先读这篇** — 北极星 + 三阶段演进路线 |
| [`docs/02-product-design/需求拆解工具产品脑暴与设计文档.md`](docs/02-product-design/需求拆解工具产品脑暴与设计文档.md) | 产品愿景与范式来源（"信息采集器"隐喻出处） |
| [`docs/03-mvp/MVP需求规格PRD.md`](docs/03-mvp/MVP需求规格PRD.md) | MVP 功能规格与验收标准 |
| [`docs/01-methodology-research/AI原生开发方法论与工具链调研报告.md`](docs/01-methodology-research/AI原生开发方法论与工具链调研报告.md) | 背景调研：AI-Native SDLC 方法论 |

---

## 与现有工具的本质区别

| 工具 | 本质 | InfoLoom 的区别 |
|------|------|----------------|
| Jira / Linear | 需求**记录**工具 | 需求**工程**工具 — 从模糊想法到闭环需求 |
| Jira AI / Gitee AI | 需求**拆分**工具 | 不只拆分，还检测信息链结构性缺口 |
| MetaGPT | 需求→代码流水线 | 关心需求质量本身，不只是为了生成代码 |
| GitHub Copilot Workspace | 任务→代码加速器 | 从需求层开始，不只是任务层 |

---

## 贡献

本项目处于早期阶段，欢迎讨论范式的合理性、算法的有效性，以及任何能让"信息完备性"真正落地的想法。

---

## License

MIT — 详见 [LICENSE](LICENSE)（待补充）

---

> *"软件是物理世界的信息采集器。"* — InfoLoom 核心范式
