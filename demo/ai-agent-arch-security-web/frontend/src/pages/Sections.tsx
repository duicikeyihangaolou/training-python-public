import { useEffect, useState } from 'react'
import { Button, Card, Toast, Typography } from '@douyinfe/semi-ui'
import { api, type SectionInfo } from '../api'

export function Sections() {
  const [sections, setSections] = useState<SectionInfo[]>([])
  const [out, setOut] = useState('')
  const [loading, setLoading] = useState<string | null>(null)

  useEffect(() => {
    api.sections().then(setSections)
  }, [])

  const run = async (id: string) => {
    setLoading(id)
    try {
      const res = await api.runSection(id, { alarm_id: 'ALM-20260301-0001', max_turns: 6 })
      setOut(JSON.stringify(res, null, 2))
      Toast.success(`${id} 完成`)
    } catch (e) {
      Toast.error(String(e))
    } finally {
      setLoading(null)
    }
  }

  return (
    <div>
      <Typography.Title heading={4}>章节 API 入口（s01–s07）</Typography.Title>
      <Typography.Paragraph type="tertiary">
        Web 主路径是研判控制台；此处调用各节 Pydantic AI 实现并展示 JSON。
      </Typography.Paragraph>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginBottom: 16 }}>
        {sections.map((s) => (
          <Button
            key={s.id}
            loading={loading === s.id}
            onClick={() => run(s.id)}
            data-testid={`section-${s.id}`}
          >
            {s.id} {s.title}
          </Button>
        ))}
      </div>
      <Card title="输出">
        <pre style={{ whiteSpace: 'pre-wrap', fontSize: 12 }} data-testid="section-out">
          {out || '（点击上方按钮运行）'}
        </pre>
      </Card>
    </div>
  )
}
