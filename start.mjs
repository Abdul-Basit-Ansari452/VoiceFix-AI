// Local production preview. Run after uv sync, npm ci and npm run build.
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { resolve } from "node:path";

const root = fileURLToPath(new URL(".", import.meta.url));
const backend = resolve(root, "backend");
const frontend = resolve(root, "frontend");
const python = resolve(backend, process.platform === "win32"
  ? ".venv/Scripts/python.exe" : ".venv/bin/python");
if (!existsSync(python) || !existsSync(resolve(frontend, ".next/BUILD_ID"))) {
  console.error("Install dependencies and build the frontend first. See README.md.");
  process.exit(1);
}

const servers = [];
let stopping = false;
function stop(code) {
  if (stopping) return;
  stopping = true;
  process.exitCode = code;
  for (const server of servers) server.kill();
}
function start(cmd, args, cwd, env) {
  const server = spawn(cmd, args, { cwd, env, stdio: "inherit", windowsHide: true });
  servers.push(server);
  server.on("error", error => { console.error(error.message); stop(1); });
  server.on("exit", code => stop(code ?? 1));
}
process.on("SIGINT", () => stop(0));
process.on("SIGTERM", () => stop(0));
start(python, ["-m", "uvicorn", "voicefix.main:app", "--host", "127.0.0.1",
  "--port", "8000", "--no-access-log"], backend, process.env);
const webEnv = { ...process.env };
delete webEnv.OPENAI_API_KEY;
start(process.execPath, ["node_modules/next/dist/bin/next", "start", "-H", "localhost",
  "-p", "3000"], frontend, webEnv);
