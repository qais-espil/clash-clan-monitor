import { defineConfig } from "@playwright/test";
import { existsSync } from "node:fs";
import path from "node:path";

const backend = path.resolve("../backend");
const python = [".venv", ".vev"].map(dir =>
  path.join(backend, dir, process.platform === "win32" ? "Scripts/python.exe" : "bin/python")
).find(existsSync) ?? "python";

export default defineConfig({
  testDir: "./tests",
  workers: 1,
  use: {
    baseURL: "http://127.0.0.1:13100",
    channel: process.env.PW_CHANNEL || undefined,
    viewport: { width: 1440, height: 980 },
    timezoneId: "UTC",
  },
  webServer: [
    {
      command: '"' + python + '" -m app.demo --port 18010',
      cwd: backend,
      url: "http://127.0.0.1:18010/health",
      timeout: 60000,
    },
    {
      command: "node node_modules/next/dist/bin/next start -H 127.0.0.1 -p 13100",
      env: { API_BASE_URL: "http://127.0.0.1:18010" },
      url: "http://127.0.0.1:13100",
      timeout: 60000,
    },
  ],
});
