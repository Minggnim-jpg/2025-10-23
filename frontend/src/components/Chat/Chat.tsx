import React, { useState, useEffect, useRef } from 'react';
import { 
  Input, 
  Button, 
  List, 
  Typography, 
  Card, 
  Space, 
  Tag, 
  message,
  Spin,
  BackTop
} from 'antd';
import { 
  SendOutlined, 
  UserOutlined, 
  RobotOutlined,
  FileTextOutlined,
  ArrowLeftOutlined
} from '@ant-design/icons';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';

const { TextArea } = Input;
const { Title, Text } = Typography;

interface Message {
  id: string;
  type: 'user' | 'assistant';
  content: string;
  timestamp: string;
  citations?: Citation[];
}

interface Citation {
  chunk_id: string;
  page: number;
  text_snippet: string;
  score: number;
  rank: number;
}

interface ChatResponse {
  answer: string;
  citations: Citation[];
  used_model: string;
  message: string;
}

interface Document {
  doc_id: string;
  name: string;
  status: string;
}

const ChatComponent: React.FC = () => {
  const { docId } = useParams<{ docId: string }>();
  const navigate = useNavigate();
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [loading, setLoading] = useState(false);
  const [document, setDocument] = useState<Document | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // 获取文档信息
  const fetchDocument = async () => {
    if (!docId) return;
    
    try {
      const response = await axios.get(`/api/documents/${docId}/status`);
      setDocument({
        doc_id: docId,
        name: `文档 ${docId.slice(0, 8)}...`,
        status: response.data.status
      });
    } catch (error) {
      console.error('Fetch document error:', error);
      message.error('获取文档信息失败');
    }
  };

  // 发送消息
  const handleSendMessage = async () => {
    if (!inputValue.trim() || loading || !docId) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      type: 'user',
      content: inputValue.trim(),
      timestamp: new Date().toISOString(),
    };

    setMessages(prev => [...prev, userMessage]);
    setInputValue('');
    setLoading(true);

    try {
      const response = await axios.post<ChatResponse>('/api/chat/ask', {
        doc_id: docId,
        question: userMessage.content,
        top_k: 8,
        use_rerank: true,
      });

      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        type: 'assistant',
        content: response.data.answer,
        timestamp: new Date().toISOString(),
        citations: response.data.citations,
      };

      setMessages(prev => [...prev, assistantMessage]);
    } catch (error) {
      console.error('Send message error:', error);
      message.error('发送消息失败，请重试');
      
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        type: 'assistant',
        content: '抱歉，我暂时无法回答您的问题。请稍后重试。',
        timestamp: new Date().toISOString(),
      };
      
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setLoading(false);
    }
  };

  // 处理键盘事件
  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  // 滚动到底部
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    fetchDocument();
  }, [docId]);

  if (!docId) {
    return (
      <div style={{ textAlign: 'center', padding: '40px 0' }}>
        <Title level={3}>文档ID无效</Title>
        <Button type="primary" onClick={() => navigate('/')}>
          返回文档列表
        </Button>
      </div>
    );
  }

  return (
    <div className="chat-container">
      {/* 头部 */}
      <div style={{ 
        display: 'flex', 
        alignItems: 'center', 
        marginBottom: 16,
        paddingBottom: 16,
        borderBottom: '1px solid #f0f0f0'
      }}>
        <Button 
          icon={<ArrowLeftOutlined />} 
          onClick={() => navigate('/')}
          style={{ marginRight: 16 }}
        >
          返回
        </Button>
        <FileTextOutlined style={{ fontSize: 20, marginRight: 8 }} />
        <Title level={4} style={{ margin: 0 }}>
          {document?.name || '加载中...'}
        </Title>
        {document?.status === 'ready' && (
          <Tag color="green" style={{ marginLeft: 8 }}>就绪</Tag>
        )}
      </div>

      {/* 消息列表 */}
      <div className="chat-messages">
        {messages.length === 0 ? (
          <div style={{ 
            textAlign: 'center', 
            padding: '40px 0',
            color: '#999'
          }}>
            <RobotOutlined style={{ fontSize: 48, marginBottom: 16 }} />
            <div>开始与文档对话吧！</div>
            <div style={{ fontSize: 12, marginTop: 8 }}>
              您可以询问文档中的任何内容
            </div>
          </div>
        ) : (
          <List
            dataSource={messages}
            renderItem={(message) => (
              <List.Item style={{ border: 'none', padding: '8px 0' }}>
                <div className={`message-item message-${message.type}`}>
                  <div style={{ 
                    display: 'flex', 
                    alignItems: 'flex-start',
                    marginBottom: 8
                  }}>
                    {message.type === 'user' ? (
                      <UserOutlined style={{ 
                        fontSize: 16, 
                        marginRight: 8, 
                        marginTop: 2,
                        color: '#1890ff'
                      }} />
                    ) : (
                      <RobotOutlined style={{ 
                        fontSize: 16, 
                        marginRight: 8, 
                        marginTop: 2,
                        color: '#52c41a'
                      }} />
                    )}
                    <div style={{ flex: 1 }}>
                      <div className="message-content">
                        {message.content}
                      </div>
                      {message.citations && message.citations.length > 0 && (
                        <div className="message-citations">
                          <Text type="secondary" style={{ fontSize: 12 }}>
                            参考资料:
                          </Text>
                          {message.citations.map((citation, index) => (
                            <div key={index} className="citation-item">
                              <Space>
                                <Tag size="small">第{citation.page}页</Tag>
                                <Text style={{ fontSize: 12 }}>
                                  {citation.text_snippet}
                                </Text>
                                <Text type="secondary" style={{ fontSize: 11 }}>
                                  相似度: {(citation.score * 100).toFixed(1)}%
                                </Text>
                              </Space>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              </List.Item>
            )}
          />
        )}
        
        {loading && (
          <div style={{ textAlign: 'center', padding: '16px 0' }}>
            <Spin size="small" />
            <Text type="secondary" style={{ marginLeft: 8 }}>
              正在思考中...
            </Text>
          </div>
        )}
        
        <div ref={messagesEndRef} />
      </div>

      {/* 输入框 */}
      <div className="chat-input">
        <TextArea
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          onKeyPress={handleKeyPress}
          placeholder="输入您的问题..."
          autoSize={{ minRows: 1, maxRows: 4 }}
          disabled={loading || document?.status !== 'ready'}
        />
        <Button
          type="primary"
          icon={<SendOutlined />}
          onClick={handleSendMessage}
          loading={loading}
          disabled={!inputValue.trim() || document?.status !== 'ready'}
        >
          发送
        </Button>
      </div>

      <BackTop />
    </div>
  );
};

export default ChatComponent;
