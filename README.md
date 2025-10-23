# Chat with Your Docs - RAG系统

基于RAG（检索增强生成）的文档问答系统，支持PDF和DOCX文档上传、解析和智能问答。

## 🚀 功能特性

- **文档上传**: 支持PDF和DOCX格式文档上传
- **智能解析**: 自动提取文档文本内容和页码信息
- **文本分块**: 智能分块处理，保持语义完整性
- **向量化**: 使用bge-large-zh模型生成高质量中文向量
- **向量检索**: FAISS高效相似度搜索
- **智能问答**: 基于通义千问的LLM生成答案
- **引用追踪**: 提供答案来源和页码引用
- **实时状态**: 文档处理进度实时显示

## 🏗️ 系统架构

```
前端 (React) ←→ 后端 (FastAPI) ←→ 各模块服务
                      ↓
                  向量库 (FAISS)
                      ↓
                元数据存储 (SQLite)
                      ↓
                LLM接口 (阿里云百炼)
```

## 📋 技术栈

- **后端**: FastAPI + Python 3.11
- **前端**: React + TypeScript + Ant Design
- **数据库**: SQLite + FAISS
- **向量化**: bge-large-zh-v1.5
- **LLM**: 阿里云百炼（通义千问）
- **文档解析**: pdfplumber + python-docx
- **日志**: Winston风格结构化日志

## 🛠️ 安装和运行

### 环境要求

- Python 3.11+
- Node.js 16+
- Redis (可选，用于缓存)

### 后端安装

1. **克隆项目**
```bash
git clone <repository-url>
cd rag-system
```

2. **安装Python依赖**
```bash
cd backend
pip install -r requirements.txt
```

3. **配置环境变量**
```bash
cp env.example .env
# 编辑.env文件，填入必要的配置
```

4. **初始化数据库**
```bash
python scripts/init_db.py
```

5. **启动后端服务**
```bash
python run.py
```

### 前端安装

1. **安装Node.js依赖**
```bash
cd frontend
npm install
```

2. **启动前端服务**
```bash
npm start
```

## 📖 API文档

启动后端服务后，访问以下地址查看API文档：

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### 主要API端点

- `POST /api/upload` - 上传文档
- `GET /api/documents/{doc_id}/status` - 查询文档状态
- `GET /api/documents` - 获取文档列表
- `DELETE /api/documents/{doc_id}` - 删除文档
- `POST /api/chat/ask` - 问答接口
- `GET /api/health` - 健康检查

## 🔧 配置说明

### 环境变量配置

```bash
# 应用配置
APP_NAME="Chat with Your Docs"
DEBUG=true
HOST=0.0.0.0
PORT=8000

# 数据库配置
DATABASE_URL="sqlite:///./data/database/rag_system.db"

# 文件存储配置
UPLOAD_DIR="./data/uploads"
MAX_FILE_SIZE=20971520  # 20MB

# 向量化模型配置
EMBEDDING_MODEL="bge-large-zh-v1.5"
EMBEDDING_DIMENSION=1024

# LLM配置
LLM_PROVIDER="alibaba"
ALIBABA_API_KEY="your_api_key"
ALIBABA_MODEL="qwen-turbo"

# 检索配置
DEFAULT_TOP_K=8
SIMILARITY_THRESHOLD=0.7
USE_RERANK=true
```

## 📁 项目结构

```
rag-system/
├── backend/                 # 后端代码
│   ├── app/
│   │   ├── api/            # API路由
│   │   ├── config/         # 配置管理
│   │   ├── core/           # 核心功能
│   │   ├── models/         # 数据模型
│   │   ├── services/       # 业务服务
│   │   └── workers/        # 异步任务
│   ├── scripts/            # 脚本文件
│   └── requirements.txt    # Python依赖
├── frontend/               # 前端代码
├── data/                   # 数据存储
│   ├── uploads/           # 上传文件
│   ├── vectors/           # 向量索引
│   └── database/          # 数据库文件
└── logs/                  # 日志文件
```

## 🔍 使用示例

### 1. 上传文档

```bash
curl -X POST "http://localhost:8000/api/upload" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@document.pdf"
```

### 2. 查询文档状态

```bash
curl "http://localhost:8000/api/documents/{doc_id}/status"
```

### 3. 问答

```bash
curl -X POST "http://localhost:8000/api/chat/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "doc_id": "your_doc_id",
    "question": "文档的主要内容是什么？",
    "top_k": 8,
    "use_rerank": true
  }'
```

## 🐳 Docker部署

### 构建镜像

```bash
# 构建后端镜像
cd backend
docker build -t rag-backend .

# 构建前端镜像
cd ../frontend
docker build -t rag-frontend .
```

### 使用Docker Compose

```bash
docker-compose up -d
```

## 📊 性能指标

- **文档处理**: 50页文档 ≤ 120秒
- **向量检索**: 平均响应时间 < 100ms
- **问答生成**: 平均响应时间 < 3秒
- **并发支持**: 支持多用户同时使用

## 🔒 安全特性

- 文件类型验证
- 文件大小限制
- 输入参数验证
- SQL注入防护
- XSS防护
- 速率限制

## 📝 开发指南

### 代码规范

- 使用JSDoc3风格的注释
- 遵循PEP 8 Python代码规范
- 使用Winston风格的日志记录
- 编写单元测试和集成测试

### 日志记录

系统使用结构化日志记录，包含以下级别：

- `DEBUG`: 调试信息
- `INFO`: 一般信息
- `WARNING`: 警告信息
- `ERROR`: 错误信息
- `CRITICAL`: 严重错误

### 测试

```bash
# 运行单元测试
pytest tests/

# 运行集成测试
pytest tests/integration/

# 运行性能测试
pytest tests/performance/
```

## 🤝 贡献指南

1. Fork项目
2. 创建功能分支
3. 提交更改
4. 推送到分支
5. 创建Pull Request

## 📄 许可证

MIT License

## 🆘 常见问题

### Q: 如何更换LLM模型？
A: 修改`.env`文件中的`LLM_PROVIDER`和相应的API配置。

### Q: 如何调整文本分块大小？
A: 修改`.env`文件中的`CHUNK_SIZE`和`CHUNK_OVERLAP`参数。

### Q: 如何提高检索精度？
A: 启用重排序功能（`USE_RERANK=true`）或调整`SIMILARITY_THRESHOLD`。

### Q: 如何处理大文件？
A: 增加`MAX_FILE_SIZE`限制，但注意内存使用。

## 📞 技术支持

如有问题，请提交Issue或联系开发团队。

---

**注意**: 这是一个MVP版本，生产环境使用前请进行充分测试和安全评估。
