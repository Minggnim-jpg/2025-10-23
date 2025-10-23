#!/bin/bash

# RAG系统测试脚本
# 使用方法: ./test.sh

set -e

echo "🧪 开始测试RAG系统..."

# 获取服务器IP（如果没有提供）
if [ -z "$1" ]; then
    echo "请输入服务器IP地址:"
    read SERVER_IP
else
    SERVER_IP=$1
fi

echo "🔍 测试服务器: $SERVER_IP"

# 测试后端健康检查
echo "🏥 测试后端健康检查..."
if curl -f "http://$SERVER_IP:8000/api/health" > /dev/null 2>&1; then
    echo "✅ 后端服务健康检查通过"
else
    echo "❌ 后端服务健康检查失败"
    exit 1
fi

# 测试前端访问
echo "🌐 测试前端访问..."
if curl -f "http://$SERVER_IP:3000" > /dev/null 2>&1; then
    echo "✅ 前端服务访问正常"
else
    echo "❌ 前端服务访问失败"
    exit 1
fi

# 测试API文档
echo "📚 测试API文档..."
if curl -f "http://$SERVER_IP:8000/docs" > /dev/null 2>&1; then
    echo "✅ API文档访问正常"
else
    echo "❌ API文档访问失败"
fi

# 测试文档列表API
echo "📄 测试文档列表API..."
RESPONSE=$(curl -s "http://$SERVER_IP:8000/api/documents")
if echo "$RESPONSE" | grep -q "documents"; then
    echo "✅ 文档列表API正常"
else
    echo "❌ 文档列表API异常"
    echo "响应: $RESPONSE"
fi

echo ""
echo "🎉 基础测试完成！"
echo ""
echo "📋 访问地址："
echo "   前端界面: http://$SERVER_IP:3000"
echo "   后端API: http://$SERVER_IP:8000"
echo "   API文档: http://$SERVER_IP:8000/docs"
echo ""
echo "📝 下一步测试："
echo "   1. 打开浏览器访问前端界面"
echo "   2. 上传一个PDF或DOCX文档"
echo "   3. 等待文档处理完成"
echo "   4. 尝试提问"
echo ""
echo "🔧 如果遇到问题："
echo "   查看日志: docker-compose -f docker-compose.prod.yml logs"
echo "   重启服务: docker-compose -f docker-compose.prod.yml restart"
