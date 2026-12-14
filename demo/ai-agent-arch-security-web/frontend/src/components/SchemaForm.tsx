import { Form, Button, Space } from '@douyinfe/semi-ui'
import type { ReactNode } from 'react'

type Props = {
  title: string
  initValues?: Record<string, unknown>
  onSubmit: (values: Record<string, unknown>) => void | Promise<void>
  children: ReactNode
  submitText?: string
  loading?: boolean
}

export function SchemaForm({
  title,
  initValues,
  onSubmit,
  children,
  submitText = '提交',
  loading,
}: Props) {
  return (
    <div>
      <h3 style={{ marginBottom: 12 }}>{title}</h3>
      <Form initValues={initValues} onSubmit={onSubmit}>
        {children}
        <Space style={{ marginTop: 16 }}>
          <Button htmlType="submit" theme="solid" loading={loading} data-testid="submit-run">
            {submitText}
          </Button>
        </Space>
      </Form>
    </div>
  )
}
