# 🚀 RAG系统快速启动指南

## 📋 系统概述

这是一个完整的RAG（检索增强生成）文档问答系统，支持PDF和DOCX文档上传、智能解析、向量检索和AI问答。

## 🛠️ 技术栈

- **后端**: FastAPI + Python 3.11
- **前端**: React + TypeScript + Ant Design  
- **数据库**: SQLite + FAISS
- **向量化**: bge-large-zh-v1.5
- **LLM**: 阿里云百炼（通义千问）
- **部署**: Docker + Docker Compose

## ⚡ 快速开始

### 方法一：Docker Compose（推荐）

1. **克隆项目**
```bash
git clone <repository-url>
cd rag-system
```

2. **配置环境变量**
```bash
cp env.example .env
# 编辑.env文件，填入阿里云API密钥
```

3. **启动服务**
```bash
docker-compose up -d
```

4. **访问应用**
- 前端: http://localhost:3000
- 后端API: http://localhost:8000
- API文档: http://localhost:8000/docs

### 方法二：本地开发

#### 后端启动

1. **安装Python依赖**
```bash
cd backend
pip install -r requirements.txt
```

2. **配置环境**
```bash
cp env.example .env
# 编辑.env文件
```

3. **初始化数据库**
```bash
python scripts/init_db.py
```

4. **启动后端**
```bash
python run.py
```

#### 前端启动

1. **安装Node.js依赖**
```bash
cd frontend
npm install
```

2. **启动前端**
```bash
npm start
```

## 🔧 配置说明

### 必需配置

在`.env`文件中配置以下参数：

```bash
# 阿里云API配置（必需）
ALIBABA_API_KEY=your_alibaba_api_key
ALIBABA_MODEL=qwen-turbo

# 应用配置
DEBUG=true
HOST=0.0.0.0
PORT=8000

# 文件存储
UPLOAD_DIR=./data/uploads
VECTOR_DIR=./data/vectors
MAX_FILE_SIZE=20971520  # 20MB

# 向量化模型
EMBEDDING_MODEL=bge-large-zh-v1.5
EMBEDDING_DIMENSION=1024

# 检索配置
DEFAULT_TOP_K=8
SIMILARITY_THRESHOLD=0.7
USE_RERANK=true
```

### 获取阿里云API密钥

1. 访问 [阿里云百炼平台](https://bailian.console.aliyun.com/)
2. 注册/登录账号
3. 创建API密钥
4. 将密钥填入`.env`文件

## 📖 使用指南

### 1. 上传文档

- 支持格式：PDF、DOCX
- 文件大小：最大20MB
- 上传方式：拖拽或点击上传

### 2. 文档处理

系统会自动进行以下处理：
1. **解析**: 提取文本内容和页码信息
2. **分块**: 将文本分割成语义完整的块
3. **向量化**: 使用bge-large-zh生成向量
4. **索引**: 建立FAISS向量索引

### 3. 开始问答

文档处理完成后，可以：
- 输入问题获取AI回答
- 查看答案的引用来源
- 支持多轮对话

## 🔍 API接口

### 主要端点

- `POST /api/upload` - 上传文档
- `GET /api/documents` - 获取文档列表
- `GET /api/documents/{doc_id}/status` - 查询文档状态
- `POST /api/chat/ask` - 问答接口
- `DELETE /api/documents/{doc_id}` - 删除文档
- `GET /api/health` - 健康检查

### 示例请求

```bash
# 上传文档
curl -X POST "http://localhost:8000/api/upload" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@document.pdf"

# 问答
curl -X POST "http://localhost:8000/api/chat/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "doc_id": "your_doc_id",
    "question": "文档的主要内容是什么？",
    "top_k": 8,
    "use_rerank": true
  }'
```

## 🐛 故障排除

### 常见问题

1. **模型下载失败**
   - 检查网络连接
   - 确保有足够的磁盘空间
   - 首次运行会自动下载模型

2. **API调用失败**
   - 检查API密钥是否正确
   - 确认API额度是否充足
   - 查看日志文件排查错误

3. **文档处理失败**
   - 检查文件格式是否支持
   - 确认文件大小是否超限
   - 查看处理状态和错误信息

### 日志查看

```bash
# Docker方式
docker-compose logs -f backend

# 本地方式
tail -f logs/app.log
```

## 📊 性能优化

### 系统要求

- **CPU**: 4核以上
- **内存**: 8GB以上
- **磁盘**: 10GB以上可用空间
- **网络**: 稳定的互联网连接

### 优化建议

1. **模型缓存**: 首次下载后模型会缓存，后续启动更快
2. **批量处理**: 支持批量上传多个文档
3. **并发限制**: 根据硬件配置调整并发数
4. **存储优化**: 定期清理不需要的文档和向量

## 🔒 安全注意事项

1. **API密钥**: 不要在代码中硬编码API密钥
2. **文件上传**: 限制文件类型和大小
3. **访问控制**: 生产环境建议添加认证
4. **数据备份**: 定期备份重要数据

## 📈 监控和维护

### 健康检查

访问 `http://localhost:8000/api/health` 查看系统状态

### 系统监控

- 文档处理进度
- API调用统计
- 错误日志记录
- 性能指标监控

## 🆘 技术支持

如遇问题，请：

1. 查看日志文件
2. 检查配置参数
3. 确认网络连接
4. 提交Issue反馈

---

**注意**: 这是一个MVP版本，生产环境使用前请进行充分测试和安全评估。
