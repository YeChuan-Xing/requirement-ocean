# InfoLoom - 需求拆解工具后端

基于 5W1H+D 方法论的需求拆解与闭环检测系统。

## 快速启动

```powershell
cd D:\workspace\requirement-ocean\backend
.\start.ps1
```

服务启动后访问 http://localhost:8000

## API 接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/` | GET | 服务状态 |
| `/api/dialog/start` | POST | 开始新对话 |
| `/api/dialog/{session_id}/message` | POST | 发送消息 |
| `/api/requirements/{id}` | GET | 获取需求数据 |
| `/api/closure/check/{decision_id}` | POST | 单决策闭环检测 |
| `/api/closure/check-all` | POST | 全量闭环检测 |

## 对话流程

1. **意图理解** - 用户描述业务需求，系统提取决策域
2. **维度展开** - 按 5W1H+D 展开信息维度，补充采集点和数据源
3. **闭环检测** - 5 种闭环规则自动检测缺口
4. **结构化输出** - 生成需求规格说明文档

## 闭环检测规则

| 规则 | 说明 |
|------|------|
| DECISION_WITHOUT_INFO | 决策缺少支撑信息 |
| INFO_WITHOUT_SOURCE | 信息缺少数据来源 |
| ACTION_WITHOUT_DECISION | 行动缺少决策依据 |
| FEEDBACK_LOOP_BREAK | 反馈链路断裂 |
| ORPHAN_INFO | 孤立信息未关联决策 |

## 技术栈

- Python 3.10 + FastAPI + Pydantic v2
- JSON 文件存储（开发阶段）
- Mock LLM（待接入真实 AI）
