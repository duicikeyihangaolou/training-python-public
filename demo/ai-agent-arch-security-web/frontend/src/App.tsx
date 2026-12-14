import { Layout, Nav } from '@douyinfe/semi-ui'
import { Link, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { AlarmsList } from './pages/AlarmsList'
import { RunJudge } from './pages/RunJudge'
import { RunDetail } from './pages/RunDetail'
import { Sections } from './pages/Sections'
import { Chat } from './pages/Chat'
import './App.css'

const { Header, Sider, Content } = Layout

export default function App() {
  const loc = useLocation()
  const selected = loc.pathname.startsWith('/sections')
    ? 'sections'
    : loc.pathname.startsWith('/chat')
      ? 'chat'
      : loc.pathname.startsWith('/runs')
        ? 'runs'
        : 'alarms'

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Header style={{ background: 'var(--semi-color-bg-1)', padding: '0 16px' }}>
        <div style={{ fontWeight: 600, lineHeight: '60px' }}>
          AI 智能体架构与安全 · Web 控制台（Pydantic AI）
        </div>
      </Header>
      <Layout>
        <Sider style={{ background: 'var(--semi-color-bg-1)' }}>
          <Nav
            selectedKeys={[selected]}
            items={[
              { itemKey: 'alarms', text: '告警列表', to: '/' },
              { itemKey: 'runs', text: '新建研判', to: '/runs/new' },
              { itemKey: 'chat', text: 'Agent 对话', to: '/chat' },
              { itemKey: 'sections', text: '章节 API', to: '/sections' },
            ].map((i) => ({
              itemKey: i.itemKey,
              text: <Link to={i.to}>{i.text}</Link>,
            }))}
            style={{ maxWidth: 220, height: '100%' }}
          />
        </Sider>
        <Content style={{ padding: 24 }}>
          <Routes>
            <Route path="/" element={<AlarmsList />} />
            <Route path="/runs/new" element={<RunJudge />} />
            <Route path="/runs/:id" element={<RunDetail />} />
            <Route path="/chat" element={<Chat />} />
            <Route path="/sections" element={<Sections />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  )
}
