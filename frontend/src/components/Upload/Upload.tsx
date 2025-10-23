import React, { useState, useCallback } from 'react';
import { Upload, message, Button, Progress, Typography } from 'antd';
import { InboxOutlined, UploadOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';

const { Dragger } = Upload;
const { Title } = Typography;

interface UploadResponse {
  doc_id: string;
  status: string;
  message: string;
}

const UploadComponent: React.FC = () => {
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const navigate = useNavigate();

  const handleUpload = useCallback(async (file: File) => {
    setUploading(true);
    setUploadProgress(0);

    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await axios.post<UploadResponse>('/api/upload', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
        onUploadProgress: (progressEvent) => {
          if (progressEvent.total) {
            const progress = Math.round((progressEvent.loaded * 100) / progressEvent.total);
            setUploadProgress(progress);
          }
        },
      });

      if (response.data.doc_id) {
        message.success('文件上传成功！');
        // 跳转到文档列表页面
        navigate('/');
      } else {
        message.error('上传失败，请重试');
      }
    } catch (error) {
      console.error('Upload error:', error);
      message.error('上传失败，请检查文件格式和大小');
    } finally {
      setUploading(false);
      setUploadProgress(0);
    }
  }, [navigate]);

  const uploadProps = {
    name: 'file',
    multiple: false,
    accept: '.pdf,.docx',
    beforeUpload: (file: File) => {
      // 检查文件类型
      const isValidType = file.type === 'application/pdf' || 
                         file.type === 'application/vnd.openxmlformats-officedocument.wordprocessingml.document';
      
      if (!isValidType) {
        message.error('只支持PDF和DOCX格式的文件！');
        return false;
      }

      // 检查文件大小 (20MB)
      const isLt20M = file.size / 1024 / 1024 < 20;
      if (!isLt20M) {
        message.error('文件大小不能超过20MB！');
        return false;
      }

      handleUpload(file);
      return false; // 阻止默认上传行为
    },
    showUploadList: false,
  };

  return (
    <div className="upload-container">
      <Title level={2}>上传文档</Title>
      
      <Dragger {...uploadProps} disabled={uploading}>
        <p className="ant-upload-drag-icon">
          <InboxOutlined />
        </p>
        <p className="ant-upload-text">
          {uploading ? '正在上传...' : '点击或拖拽文件到此区域上传'}
        </p>
        <p className="ant-upload-hint">
          支持PDF和DOCX格式，文件大小不超过20MB
        </p>
      </Dragger>

      {uploading && (
        <div style={{ marginTop: 16 }}>
          <Progress percent={uploadProgress} status="active" />
          <p style={{ textAlign: 'center', marginTop: 8 }}>
            正在上传文件，请稍候...
          </p>
        </div>
      )}

      <div style={{ marginTop: 24, textAlign: 'center' }}>
        <Button 
          type="primary" 
          onClick={() => navigate('/')}
          icon={<UploadOutlined />}
        >
          查看已上传文档
        </Button>
      </div>
    </div>
  );
};

export default UploadComponent;
