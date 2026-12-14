export type Alarm = {
  alarm_id: string
  title: string
  severity: string
  ne_id: string
  raw_text?: string
}

export type RunResult = {
  id: string
  mode: string
  alarm_id: string
  guard: boolean
  final_text: string
  tool_trace: Array<Record<string, unknown>>
  guard_log: string[]
  prompt_tokens: number
  completion_tokens: number
  llm_calls: number
  stopped_reason: string
  extra?: Record<string, unknown>
}

export type SectionInfo = { id: string; title: string }

export type ChatMessage = {
  role: 'user' | 'assistant'
  content: string
  tool_trace?: Array<Record<string, unknown>>
  guard_log?: string[]
  prompt_tokens?: number
  completion_tokens?: number
  llm_calls?: number
}

export type ChatSession = {
  id: string
  alarm_id: string | null
  guard: boolean
  messages: ChatMessage[]
}

export type ChatTurnResult = {
  session_id: string
  reply: string
  tool_trace: Array<Record<string, unknown>>
  guard_log: string[]
  prompt_tokens: number
  completion_tokens: number
  llm_calls: number
  messages: ChatMessage[]
}

async function json<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...(init?.headers || {}) },
    ...init,
  })
  if (!res.ok) {
    const text = await res.text()
    throw new Error(`${res.status} ${text}`)
  }
  return res.json() as Promise<T>
}

export const api = {
  alarms: () => json<Alarm[]>('/api/alarms'),
  createRun: (body: {
    alarm_id: string
    max_turns: number
    guard: boolean
    mode: string
  }) =>
    json<RunResult>('/api/runs', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  getRun: (id: string) => json<RunResult>(`/api/runs/${id}`),
  sections: () => json<SectionInfo[]>('/api/sections'),
  runSection: (id: string, body?: Record<string, unknown>) =>
    json<Record<string, unknown>>(`/api/sections/${id}/run`, {
      method: 'POST',
      body: JSON.stringify(body || {}),
    }),
  createChatSession: (body?: { alarm_id?: string | null; guard?: boolean }) =>
    json<ChatSession>('/api/chat/sessions', {
      method: 'POST',
      body: JSON.stringify(body || { guard: true }),
    }),
  getChatSession: (id: string) => json<ChatSession>(`/api/chat/sessions/${id}`),
  deleteChatSession: (id: string) =>
    json<{ deleted: boolean }>(`/api/chat/sessions/${id}`, { method: 'DELETE' }),
  sendChatMessage: (sessionId: string, content: string) =>
    json<ChatTurnResult>(`/api/chat/sessions/${sessionId}/messages`, {
      method: 'POST',
      body: JSON.stringify({ content }),
    }),
}
