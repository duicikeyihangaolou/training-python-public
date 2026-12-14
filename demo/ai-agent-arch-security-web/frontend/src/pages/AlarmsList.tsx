import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Button, Tag } from '@douyinfe/semi-ui'
import { ListContainer } from '../components/ListContainer'
import { api, type Alarm } from '../api'

export function AlarmsList() {
  const [data, setData] = useState<Alarm[]>([])
  const [loading, setLoading] = useState(true)
  const nav = useNavigate()

  useEffect(() => {
    api
      .alarms()
      .then(setData)
      .finally(() => setLoading(false))
  }, [])

  return (
    <ListContainer
      title="告警列表"
      loading={loading}
      rowKey="alarm_id"
      data={data}
      columns={[
        { title: 'ID', dataIndex: 'alarm_id' },
        { title: '标题', dataIndex: 'title' },
        {
          title: '级别',
          dataIndex: 'severity',
          render: (v: string) => <Tag>{v}</Tag>,
        },
        { title: '网元', dataIndex: 'ne_id' },
        {
          title: '操作',
          render: (_: unknown, row: Alarm) => (
            <Button
              data-testid={`judge-${row.alarm_id}`}
              onClick={() => nav(`/runs/new?alarm_id=${encodeURIComponent(row.alarm_id)}`)}
            >
              研判
            </Button>
          ),
        },
      ]}
    />
  )
}
