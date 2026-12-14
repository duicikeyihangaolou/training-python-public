import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { Card, Typography, Spin } from '@douyinfe/semi-ui'
import { DetailContainer } from '../components/DetailContainer'
import { api, type RunResult } from '../api'

export function RunDetail() {
  const { id } = useParams()
  const [run, setRun] = useState<RunResult | null>(null)
  const [err, setErr] = useState('')

  useEffect(() => {
    if (!id) return
    api
      .getRun(id)
      .then(setRun)
      .catch((e) => setErr(String(e)))
  }, [id])

  if (err) return <Typography.Text type="danger">{err}</Typography.Text>
  if (!run) return <Spin />

  return (
    <DetailContainer
      title={`运行详情 ${run.id.slice(0, 8)}…`}
      items={[
        { key: '模式', value: run.mode },
        { key: '告警', value: run.alarm_id },
        { key: 'Guard', value: run.guard ? 'ON' : 'OFF' },
        { key: 'LLM 次数', value: <span data-testid="llm-calls">{run.llm_calls}</span> },
        {
          key: 'Token',
          value: (
            <span data-testid="tokens">
              prompt={run.prompt_tokens} / completion={run.completion_tokens}
            </span>
          ),
        },
        { key: '停止原因', value: run.stopped_reason },
      ]}
    >
      <Card title="结论" style={{ marginTop: 16 }} data-testid="final-text">
        <pre style={{ whiteSpace: 'pre-wrap' }}>{run.final_text}</pre>
      </Card>
      <Card title="工具轨迹" style={{ marginTop: 16 }} data-testid="tool-trace">
        <pre style={{ whiteSpace: 'pre-wrap', fontSize: 12 }}>
          {JSON.stringify(run.tool_trace, null, 2)}
        </pre>
      </Card>
      <Card title="Guard 日志" style={{ marginTop: 16 }} data-testid="guard-log">
        <pre style={{ whiteSpace: 'pre-wrap' }}>
          {run.guard_log.length ? JSON.stringify(run.guard_log, null, 2) : '（无）'}
        </pre>
      </Card>
    </DetailContainer>
  )
}
