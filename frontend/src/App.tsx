import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { ConfigProvider } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import { Layout } from 'antd';
import DocumentList from './components/DocumentList/DocumentList';
import Chat from './components/Chat/Chat';
import Upload from './components/Upload/Upload';
import './App.css';

const { Header, Content, Footer } = Layout;

const App: React.FC = () => {
  return (
    <ConfigProvider locale={zhCN}>
      <Router>
        <Layout className="layout">
          <Header className="header">
            <div className="logo">
              <h1 style={{ color: 'white', margin: 0 }}>Chat with Your Docs</h1>
            </div>
          </Header>
          
          <Content className="content">
            <Routes>
              <Route path="/" element={<DocumentList />} />
              <Route path="/upload" element={<Upload />} />
              <Route path="/chat/:docId" element={<Chat />} />
            </Routes>
          </Content>
          
          <Footer className="footer">
            RAG系统 ©2025 Created by AI Assistant
          </Footer>
        </Layout>
      </Router>
    </ConfigProvider>
  );
};

export default App;
