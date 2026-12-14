import { Descriptions, Typography, Card } from '@douyinfe/semi-ui'
import type { ReactNode } from 'react'

type Item = { key: string; value: ReactNode }

type Props = {
  title: string
  items: Item[]
  children?: ReactNode
}

export function DetailContainer({ title, items, children }: Props) {
  return (
    <div>
      <Typography.Title heading={4} style={{ marginBottom: 12 }} data-testid="detail-title">
        {title}
      </Typography.Title>
      <Card>
        <Descriptions
          data={items.map((i) => ({ key: i.key, value: i.value }))}
          row
          size="medium"
        />
      </Card>
      {children}
    </div>
  )
}
