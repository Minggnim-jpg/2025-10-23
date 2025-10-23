#!/bin/bash

# RAG系统部署脚本
# 使用方法: ./deploy.sh

set -e

echo "🚀 开始部署RAG系统..."

# 检查Docker是否安装
if ! command -v docker &> /dev/null; then
    echo "❌ Docker未安装，请先安装Docker"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose未安装，请先安装Docker Compose"
    exit 1
fi

# 创建必要的目录
echo "📁 创建必要的目录..."
mkdir -p data/uploads
mkdir -p data/vectors
mkdir -p data/database
mkdir -p logs
mkdir -p ssl

# 设置目录权限
chmod 755 data/uploads
chmod 755 data/vectors
chmod 755 data/database
chmod 755 logs

# 检查环境变量文件
if [ ! -f "production.env" ]; then
    echo "❌ 未找到production.env文件，请先创建配置文件"
    exit 1
fi

# 检查API密钥是否配置
if grep -q "your_alibaba_api_key_here" production.env; then
    echo "⚠️  请先在production.env中配置你的阿里云API密钥"
    echo "   编辑production.env文件，将ALIBABA_API_KEY替换为你的实际API密钥"
    exit 1
fi

# 停止现有服务
echo "🛑 停止现有服务..."
docker-compose -f docker-compose.prod.yml down || true

# 构建镜像
echo "🔨 构建Docker镜像..."
docker-compose -f docker-compose.prod.yml build

# 启动服务
echo "🚀 启动服务..."
docker-compose -f docker-compose.prod.yml up -d

# 等待服务启动
echo "⏳ 等待服务启动..."
sleep 30

# 检查服务状态
echo "🔍 检查服务状态..."
docker-compose -f docker-compose.prod.yml ps

# 检查健康状态
echo "🏥 检查服务健康状态..."
if curl -f http://localhost:8000/api/health > /dev/null 2>&1; then
    echo "✅ 后端服务运行正常"
else
    echo "❌ 后端服务启动失败"
    docker-compose -f docker-compose.prod.yml logs backend
    exit 1
fi

if curl -f http://localhost:3000 > /dev/null 2>&1; then
    echo "✅ 前端服务运行正常"
else
    echo "❌ 前端服务启动失败"
    docker-compose -f docker-compose.prod.yml logs frontend
    exit 1
fi

echo "🎉 部署完成！"
echo ""
echo "📋 服务访问地址："
echo "   前端: http://你的公网IP:3000"
echo "   后端API: http://你的公网IP:8000"
echo "   API文档: http://你的公网IP:8000/docs"
echo ""
echo "📊 查看服务状态: docker-compose -f docker-compose.prod.yml ps"
echo "📝 查看日志: docker-compose -f docker-compose.prod.yml logs"
echo "🛑 停止服务: docker-compose -f docker-compose.prod.yml down"
echo ""
echo "⚠️  下一步："
echo "   1. 配置域名和SSL证书（可选）"
echo "   2. 测试系统功能"
echo "   3. 配置防火墙和安全组"
