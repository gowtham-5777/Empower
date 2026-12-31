import { defineConfig } from "@playwright/test";
import { existsSync } from "node:fs";
const local =
  process.platform === "win32"
    ? "..\\.venv\\Scripts\\python.exe"
    : "../.venv/bin/python";
const python = existsSync(local) ? local : "python";
export default defineConfig({
  testDir: "e2e",
  workers: 1,
  timeout: 60000,
  expect: { timeout: 8000 },
  use: {
    baseURL: "http://127.0.0.1:4175",
    actionTimeout: 10000,
    channel: process.env.PW_CHANNEL,
    screenshot: "only-on-failure",
  },
  webServer: [
    {
      cwd: "../backend",
      command: python + " e2e_server.py",
      url: "http://127.0.0.1:8175/api/health",
    },
    {
      env: { VITE_ENABLE_DEMO_LOGIN: "true" },
      command:
        "npm run build -- --mode e2e --outDir dist-e2e && npm run preview -- --outDir dist-e2e --host 127.0.0.1 --port 4175 --strictPort --mode e2e",
      url: "http://127.0.0.1:4175",
    },
  ],
});
