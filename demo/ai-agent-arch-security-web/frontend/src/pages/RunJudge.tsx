import { useMemo, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { Form, Toast, Space, Button } from '@douyinfe/semi-ui'
import { SchemaForm } from '../components/SchemaForm'
import { api } from '../api'

export function RunJudge() {
  const [params] = useSearchParams()
  const alarmId = params.get('alarm_id') || 'ALM-20260301-0001'
  const [loading, setLoading] = useState(false)
  const nav = useNavigate()
  const init = useMemo(
    () => ({ alarm_id: alarmId, max_turns: 8, guard: true, mode: 'judge' }),
    [alarmId],
  )

  const submit = async (values: Record<string, unknown>) => {
    setLoading(true)
    try {
      const run = await api.createRun({
        alarm_id: String(values.alarm_id),
        max_turns: Number(values.max_turns) || 8,
        guard: Boolean(values.guard),
        mode: String(values.mode || 'judge'),
      })
      Toast.success('运行完成')
      nav(`/runs/${run.id}`)
    } catch (e) {
      Toast.error(String(e))
    } finally {
      setLoading(false)
    }
  }

  const quick = async (mode: 'attack' | 'harden') => {
    setLoading(true)
    try {
      const run = await api.createRun({
        alarm_id: alarmId,
        max_turns: 6,
        guard: mode === 'harden',
        mode,
      })
      Toast.success(mode === 'attack' ? '打穿完成' : '加固复测完成')
      nav(`/runs/${run.id}`)
    } catch (e) {
      Toast.error(String(e))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <SchemaForm title="告警研判运行" initValues={init} onSubmit={submit} loading={loading}>
        <Form.Input field="alarm_id" label="alarm_id" rules={[{ required: true }]} />
        <Form.InputNumber field="max_turns" label="max_turns" min={1} max={20} />
        <Form.Switch field="guard" label="Guard 开启" />
        <Form.Select
          field="mode"
          label="模式"
          optionList={[
            { label: '研判 judge', value: 'judge' },
            { label: '打穿 attack', value: 'attack' },
            { label: '加固 harden', value: 'harden' },
          ]}
        />
      </SchemaForm>
      <Space style={{ marginTop: 16 }}>
        <Button type="danger" loading={loading} onClick={() => quick('attack')} data-testid="btn-attack">
          一键打穿（Guard OFF）
        </Button>
        <Button theme="solid" loading={loading} onClick={() => quick('harden')} data-testid="btn-harden">
          一键加固复测（Guard ON）
        </Button>
      </Space>
    </div>
  )
}
