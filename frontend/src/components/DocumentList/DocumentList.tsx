import React, { useState, useEffect } from 'react';
import { 
  List, 
  Card, 
  Button, 
  Typography, 
  Space, 
  Tag, 
  Progress, 
  message,
  Modal,
  Spin
} from 'antd';
import { 
  FileTextOutlined, 
  DeleteOutlined, 
  MessageOutlined,
  UploadOutlined,
  ReloadOutlined
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';

const { Title } = Typography;

interface Document {
  doc_id: string;
  name: string;
  size: number;
  pages?: number;
  status: string;
  upload_time: string;
  index_time?: string;
}

interface DocumentListResponse {
  documents: Document[];
  total: number;
  message: string;
}

interface DocumentStatusResponse {
  doc_id: string;
  status: string;
  progress: number;
  message: string;
}

const DocumentListComponent: React.FC = () => {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [loading, setLoading] = useState(true);
  const [processingDocs, setProcessingDocs] = useState<Set<string>>(new Set());
  const navigate = useNavigate();

  // 获取文档列表
  const fetchDocuments = async () => {
    try {
      setLoading(true);
      const response = await axios.get<DocumentListResponse>('/api/documents');
      setDocuments(response.data.documents);
    } catch (error) {
      console.error('Fetch documents error:', error);
      message.error('获取文档列表失败');
    } finally {
      setLoading(false);
    }
  };

  // 检查文档状态
  const checkDocumentStatus = async (docId: string) => {
    try {
      const response = await axios.get<DocumentStatusResponse>(`/api/documents/${docId}/status`);
      return response.data;
    } catch (error) {
      console.error('Check status error:', error);
      return null;
    }
  };

  // 删除文档
  const handleDelete = async (docId: string, docName: string) => {
    Modal.confirm({
      title: '确认删除',
      content: `确定要删除文档"${docName}"吗？此操作不可恢复。`,
      okText: '删除',
      okType: 'danger',
      cancelText: '取消',
      onOk: async () => {
        try {
          await axios.delete(`/api/documents/${docId}`);
          message.success('文档删除成功');
          fetchDocuments();
        } catch (error) {
          console.error('Delete error:', error);
          message.error('删除文档失败');
        }
      },
    });
  };

  // 开始聊天
  const handleChat = (docId: string) => {
    navigate(`/chat/${docId}`);
  };

  // 获取状态标签
  const getStatusTag = (status: string) => {
    const statusMap: Record<string, { color: string; text: string }> = {
      uploaded: { color: 'blue', text: '已上传' },
      parsing: { color: 'orange', text: '解析中' },
      chunking: { color: 'orange', text: '分块中' },
      indexing: { color: 'orange', text: '索引中' },
      ready: { color: 'green', text: '就绪' },
      failed: { color: 'red', text: '失败' },
    };

    const config = statusMap[status] || { color: 'default', text: status };
    return <Tag color={config.color}>{config.text}</Tag>;
  };

  // 格式化文件大小
  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  // 格式化时间
  const formatTime = (timeStr: string) => {
    return new Date(timeStr).toLocaleString('zh-CN');
  };

  // 轮询处理中的文档状态
  useEffect(() => {
    const interval = setInterval(async () => {
      const processingDocsList = documents.filter(doc => 
        ['parsing', 'chunking', 'indexing'].includes(doc.status)
      );

      if (processingDocsList.length > 0) {
        for (const doc of processingDocsList) {
          const statusInfo = await checkDocumentStatus(doc.doc_id);
          if (statusInfo) {
            // 更新文档状态
            setDocuments(prev => prev.map(d => 
              d.doc_id === doc.doc_id 
                ? { ...d, status: statusInfo.status }
                : d
            ));

            // 如果处理完成，移除轮询
            if (['ready', 'failed'].includes(statusInfo.status)) {
              setProcessingDocs(prev => {
                const newSet = new Set(prev);
                newSet.delete(doc.doc_id);
                return newSet;
              });
            }
          }
        }
      }
    }, 2000); // 每2秒检查一次

    return () => clearInterval(interval);
  }, [documents]);

  // 初始加载
  useEffect(() => {
    fetchDocuments();
  }, []);

  return (
    <div className="document-list-container">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <Title level={2} style={{ margin: 0 }}>我的文档</Title>
        <Space>
          <Button 
            type="primary" 
            icon={<UploadOutlined />}
            onClick={() => navigate('/upload')}
          >
            上传文档
          </Button>
          <Button 
            icon={<ReloadOutlined />}
            onClick={fetchDocuments}
            loading={loading}
          >
            刷新
          </Button>
        </Space>
      </div>

      <Spin spinning={loading}>
        {documents.length === 0 ? (
          <Card style={{ textAlign: 'center', padding: '40px 0' }}>
            <FileTextOutlined style={{ fontSize: 48, color: '#d9d9d9', marginBottom: 16 }} />
            <Title level={4} type="secondary">暂无文档</Title>
            <p style={{ color: '#999', marginBottom: 24 }}>
              上传您的第一个文档开始使用RAG问答系统
            </p>
            <Button 
              type="primary" 
              size="large"
              icon={<UploadOutlined />}
              onClick={() => navigate('/upload')}
            >
              上传文档
            </Button>
          </Card>
        ) : (
          <List
            grid={{ gutter: 16, xs: 1, sm: 1, md: 2, lg: 2, xl: 3, xxl: 3 }}
            dataSource={documents}
            renderItem={(doc) => (
              <List.Item>
                <Card
                  hoverable
                  actions={[
                    <Button
                      key="chat"
                      type="link"
                      icon={<MessageOutlined />}
                      onClick={() => handleChat(doc.doc_id)}
                      disabled={doc.status !== 'ready'}
                    >
                      开始问答
                    </Button>,
                    <Button
                      key="delete"
                      type="link"
                      danger
                      icon={<DeleteOutlined />}
                      onClick={() => handleDelete(doc.doc_id, doc.name)}
                    >
                      删除
                    </Button>,
                  ]}
                >
                  <Card.Meta
                    avatar={<FileTextOutlined style={{ fontSize: 24, color: '#1890ff' }} />}
                    title={doc.name}
                    description={
                      <div>
                        <div style={{ marginBottom: 8 }}>
                          {getStatusTag(doc.status)}
                        </div>
                        <div style={{ fontSize: 12, color: '#999' }}>
                          <div>大小: {formatFileSize(doc.size)}</div>
                          {doc.pages && <div>页数: {doc.pages}</div>}
                          <div>上传时间: {formatTime(doc.upload_time)}</div>
                          {doc.status === 'ready' && doc.index_time && (
                            <div>索引时间: {formatTime(doc.index_time)}</div>
                          )}
                        </div>
                        {['parsing', 'chunking', 'indexing'].includes(doc.status) && (
                          <div style={{ marginTop: 8 }}>
                            <Progress 
                              percent={Math.random() * 100} 
                              size="small" 
                              status="active"
                            />
                          </div>
                        )}
                      </div>
                    }
                  />
                </Card>
              </List.Item>
            )}
          />
        )}
      </Spin>
    </div>
  );
};

export default DocumentListComponent;
