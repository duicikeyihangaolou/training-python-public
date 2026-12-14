import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './e2e',
  timeout: 180_000,
  use: {
    baseURL: 'http://127.0.0.1:5173',
    headless: true,
  },
  webServer: [
    {
      command:
        'bash -lc \'source ~/.bash_profile 2>/dev/null; cd ../backend && source .venv/bin/activate && export PYDANTIC_AI_NO_BANNER=1 PYDANTIC_AI_NO_VERSION_CHECK=1 && uvicorn app.main:app --host 127.0.0.1 --port 8000\'',
      url: 'http://127.0.0.1:8000/api/health',
      reuseExistingServer: true,
      timeout: 120_000,
    },
    {
      command: 'npm run dev -- --host 127.0.0.1 --port 5173',
      url: 'http://127.0.0.1:5173',
      reuseExistingServer: true,
      timeout: 120_000,
    },
  ],
})
