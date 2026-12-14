import { Table, Typography } from '@douyinfe/semi-ui'

type Props = {
  title: string
  // Semi Table columns are loosely typed for classroom demos
  columns: any[]
  data: any[]
  loading?: boolean
  rowKey: string
}

export function ListContainer({ title, columns, data, loading, rowKey }: Props) {
  return (
    <div>
      <Typography.Title heading={4} style={{ marginBottom: 12 }}>
        {title}
      </Typography.Title>
      <Table columns={columns} dataSource={data} loading={loading} rowKey={rowKey} pagination={false} />
    </div>
  )
}
