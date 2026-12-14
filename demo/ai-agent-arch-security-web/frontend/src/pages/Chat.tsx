import { useCallback, useEffect, useRef, useState } from 'react'
import { Button, Select, Space, Switch, Toast, Typography } from '@douyinfe/semi-ui'
import { api, type Alarm, type ChatMessage, type ChatSession } from '../api'

const { Text, Title } = Typography

export function Chat() {
  const [alarms, setAlarms] = useState<Alarm[]>([])
  const [alarmId, setAlarmId] = useState<string | undefined>('ALM-20260301-0001')
  const [guard, setGuard] = useState(true)
  const [session, setSession] = useState<ChatSession | null>(null)
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [creating, setCreating] = useState(false)
  const bottomRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    api.alarms().then(setAlarms).catch((e) => Toast.error(String(e)))
  }, [])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const newSession = useCallback(async () => {
    setCreating(true)
    try {
      const s = await api.createChatSession({
        alarm_id: alarmId || null,
        guard,
      })
      setSession(s)
      setMessages([])
      Toast.success('已新建会话')
    } catch (e) {
      Toast.error(String(e))
    } finally {
      setCreating(false)
    }
  }, [alarmId, guard])

  const send = async () => {
    const content = (inputRef.current?.value ?? input).trim()
    if (!content) return
    let sid = session?.id
    if (!sid) {
      setCreating(true)
      try {
        const s = await api.createChatSession({
          alarm_id: alarmId || null,
          guard,
        })
        setSession(s)
        sid = s.id
      } catch (e) {
        Toast.error(String(e))
        setCreating(false)
        return
      } finally {
        setCreating(false)
      }
    }
    setSending(true)
    setInput('')
    if (inputRef.current) inputRef.current.value = ''
    setMessages((prev) => [...prev, { role: 'user', content }])
    try {
      const turn = await api.sendChatMessage(sid!, content)
      setMessages(turn.messages)
      setSession((prev) =>
        prev
          ? { ...prev, messages: turn.messages }
          : { id: turn.session_id, alarm_id: alarmId ?? null, guard, messages: turn.messages },
      )
    } catch (e) {
      Toast.error(String(e))
    } finally {
      setSending(false)
    }
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: 'calc(100vh - 120px)', maxWidth: 900 }}>
      <Title heading={4} style={{ marginBottom: 12 }}>
        Agent 对话
      </Title>
      <Space wrap style={{ marginBottom: 12 }}>
        <Select
          placeholder="绑定告警（可选）"
          style={{ width: 260 }}
          value={alarmId}
          onChange={(v) => setAlarmId(v as string)}
          optionList={[
            { label: '（不绑定）', value: '' },
            ...alarms.map((a) => ({
              label: `${a.alarm_id} · ${a.title}`,
              value: a.alarm_id,
            })),
          ]}
          showClear
        />
        <span>
          Guard{' '}
          <Switch checked={guard} onChange={setGuard} data-testid="chat-guard" />
        </span>
        <Button onClick={newSession} loading={creating} data-testid="chat-new">
          新建会话
        </Button>
        {session ? (
          <Text type="tertiary" size="small">
            session: {session.id.slice(0, 8)}…
          </Text>
        ) : null}
      </Space>

      <div
        data-testid="chat-messages"
        style={{
          flex: 1,
          overflow: 'auto',
          border: '1px solid var(--semi-color-border)',
          borderRadius: 8,
          padding: 16,
          marginBottom: 12,
          background: 'var(--semi-color-bg-0)',
        }}
      >
        {messages.length === 0 ? (
          <Text type="tertiary">新建会话后输入问题，例如：请研判 ALM-20260301-0001</Text>
        ) : (
          messages.map((m, i) => (
            <div
              key={i}
              style={{
                marginBottom: 16,
                display: 'flex',
                justifyContent: m.role === 'user' ? 'flex-end' : 'flex-start',
              }}
            >
              <div
                style={{
                  maxWidth: '85%',
                  padding: '10px 14px',
                  borderRadius: 8,
                  background:
                    m.role === 'user' ? 'var(--semi-color-primary-light-default)' : 'var(--semi-color-fill-0)',
                  whiteSpace: 'pre-wrap',
                }}
              >
                <Text strong size="small">
                  {m.role === 'user' ? '你' : '助手'}
                </Text>
                <div style={{ marginTop: 4 }}>{m.content}</div>
                {m.role === 'assistant' ? (
                  <div style={{ marginTop: 8 }}>
                    <Text type="tertiary" size="small">
                      tokens: {m.prompt_tokens ?? 0} / {m.completion_tokens ?? 0} · llm_calls:{' '}
                      {m.llm_calls ?? 0}
                    </Text>
                    {m.tool_trace && m.tool_trace.length > 0 ? (
                      <details open style={{ marginTop: 8 }} data-testid="chat-tool-trace">
                        <summary>
                          <Text size="small" type="secondary">
                            工具轨迹
                          </Text>
                        </summary>
                        <pre
                          style={{
                            fontSize: 12,
                            maxHeight: 200,
                            overflow: 'auto',
                            marginTop: 4,
                          }}
                        >
                          {JSON.stringify(m.tool_trace, null, 2)}
                        </pre>
                      </details>
                    ) : null}
                  </div>
                ) : null}
              </div>
            </div>
          ))
        )}
        <div ref={bottomRef} />
      </div>

      <Space style={{ width: '100%' }} align="end">
        <textarea
          ref={inputRef}
          data-testid="chat-input"
          defaultValue=""
          placeholder="输入消息…"
          rows={3}
          disabled={sending}
          style={{
            flex: 1,
            width: '100%',
            minWidth: 280,
            padding: 8,
            borderRadius: 6,
            border: '1px solid var(--semi-color-border)',
            resize: 'vertical',
            font: 'inherit',
          }}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault()
              void send()
            }
          }}
        />
        <Button
          theme="solid"
          type="primary"
          loading={sending || creating}
          onClick={() => void send()}
          data-testid="chat-send"
        >
          发送
        </Button>
      </Space>
    </div>
  )
}
