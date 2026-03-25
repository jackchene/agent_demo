# TravelMind AI - 智能旅行规划助手

基于 LangGraph 工作流框架的智能旅行规划系统。

---

## 📁 项目结构

```
trip-planner/
├── frontend/          # Vue3 前端
├── backend/           # FastAPI + LangGraph 后端
└── README.md          # 本文件
```

---

## 🚀 快速开始

### 环境要求

- **Node.js**: >= 18.x
- **Python**: >= 3.9
- **包管理器**: npm 或 yarn

---

## 🔧 后端启动

### 1. 进入后端目录

```bash
cd backend
```

### 2. 创建虚拟环境（推荐）

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python -m venv venv
source venv/bin/activate
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 配置环境变量

复制示例配置文件并修改为你的API密钥：

```bash
cp .env.example .env
```

编辑 `.env` 文件，填入你的API密钥：

```env
# LLM配置（GLM-4）
LLM_API_KEY="your_glm_api_key_here"
LLM_MODEL_ID="glm-4"
LLM_BASE_URL="https://open.bigmodel.cn/api/paas/v4"

# 高德地图API
AMAP_API_KEY="your_amap_key_here"
```

**获取 API Key:**
- **GLM-4**: [智谱AI开放平台](https://open.bigmodel.cn/)
- **高德地图**: [高德开放平台](https://lbs.amap.com/)

### 5. 启动服务

```bash
python run.py
```

服务启动后：
- 🌐 API 地址: http://localhost:8000
- 📖 接口文档: http://localhost:8000/docs
- 🔍 健康检查: http://localhost:8000/health

### 常用命令

```bash
# 测试 LangGraph 模块
python verify_langgraph.py

# 运行测试
python tests/langgraph_graph/test_state.py
python tests/langgraph_graph/test_graph.py

# 直接启动（不通过run.py）
uvicorn app.api.main:app --reload --host 0.0.0.0 --port 8000
```

---

## 🎨 前端启动

### 1. 进入前端目录

```bash
cd frontend
```

### 2. 安装依赖

```bash
npm install
# 或
yarn install
```

### 3. 启动开发服务器

```bash
npm run dev
# 或
yarn dev
```

前端默认地址: http://localhost:5173

### 4. 生产构建

```bash
npm run build
# 或
yarn build
```

---

## 📡 API 接口

### 旅行规划接口

**POST** `/api/trip/plan-v2`

生成旅行计划（LangGraph 版本）。

**请求体:**
```json
{
  "city": "北京",
  "travel_days": 3,
  "start_date": "2024-06-01",
  "end_date": "2024-06-03",
  "preferences": ["美食", "历史文化"],
  "accommodation": "舒适型",
  "transportation": "飞机",
  "free_text_input": ""
}
```

**响应:**
```json
{
  "success": true,
  "message": "生成成功(LangGraph)",
  "data": {
    "city": "北京",
    "days": [...],
    "weather_info": [...],
    "budget": {...}
  }
}
```

### 健康检查

**GET** `/api/trip/health-v2`

```json
{
  "status": "healthy",
  "framework": "LangGraph",
  "version": "0.0.48"
}
```

---

## 📁 核心模块说明

### LangGraph 工作流

```
backend/app/langgraph_graph/
├── state.py                 # 状态定义（TypedDict）
├── graph.py                 # 工作流图构建
├── nodes/                   # 工作节点
│   ├── attraction_node.py   # 景点搜索
│   ├── guide_node.py        # 攻略检索（RAG）
│   ├── hotel_node.py        # 酒店搜索
│   ├── weather_node.py      # 天气查询
│   └── planner_node.py      # LLM 规划
└── tools/                   # 工具定义
    └── map_tools.py         # 地图工具
```

### 服务层

```
backend/app/services/
├── amap_service.py          # 高德地图 API
├── llm_service_langchain.py # LangChain LLM
├── rag/                     # RAG 相关
└── unsplash_service.py      # 图片搜索
```

---

## 🔍 故障排查

### 后端问题

**Q: 导入错误 `No module named 'app'`**
```bash
# 确保在 backend 目录运行
cd backend
python run.py
```

**Q: 环境变量未加载**
```bash
# 检查 .env 文件是否存在
ls -la .env

# 手动设置（Windows PowerShell）
$env:AMAP_API_KEY="your_key"
$env:LLM_API_KEY="your_key"
```

**Q: LangGraph 模块导入失败**
```bash
# 验证安装
python verify_langgraph.py

# 重新安装
pip install langgraph>=0.0.48 langchain>=0.1.2
```

### 前端问题

**Q: 端口被占用**
```bash
# 更换端口
npm run dev -- --port 3000
```

**Q: API 请求失败**
检查 `frontend/src/services/api.ts` 中的 `BASE_URL` 配置：
```typescript
const BASE_URL = 'http://localhost:8000/api'  // 确保后端地址正确
```

---

## 📚 文档索引

| 文档 | 说明 |
|------|------|
| [backend/CLEANUP_REPORT.md](backend/CLEANUP_REPORT.md) | 迁移报告（CrewAI → LangGraph） |
| [backend/docs/langgraph_tutorial/RESOURCES.md](backend/docs/langgraph_tutorial/RESOURCES.md) | 学习资源汇总 |
| [backend/tests/README.md](backend/tests/README.md) | 测试说明 |

---

## 🛠 技术栈

### 后端
- **框架**: FastAPI
- **工作流**: LangGraph v0.0.48
- **LLM**: LangChain + GLM-4 (OpenAI 兼容)
- **地图**: 高德地图 API

### 前端
- **框架**: Vue 3 + TypeScript
- **构建**: Vite
- **UI**: Ant Design Vue
- **路由**: Vue Router

---

## 📄 License

MIT License

---

**祝你使用愉快！** 🌍✈️
