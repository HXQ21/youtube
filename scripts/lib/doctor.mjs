// `food.mjs doctor`: the environment report. Only Node built-ins and blender-exe.mjs (itself built-ins only) are
// imported here, so it runs before `npm install` and names what is missing instead of crashing on a missing package.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFileSync, spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { findBlender } from "./blender-exe.mjs";

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const MISSING_NPM = "THIẾU (chạy npm install)";
/** the Node packages the pipeline loads: zod (every command), Remotion (assemble, studio, still) */
export const NODE_PACKAGES = ["zod", "remotion", "@remotion/bundler", "@remotion/renderer", "@remotion/cli", "react", "react-dom"];

const tool = (bin, a = ["-version"]) => { try { return execFileSync(bin, a, { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"], timeout: 60000 }).split(/\r?\n/)[0]; } catch { return null; } };
const readJson = (f) => JSON.parse(fs.readFileSync(f, "utf8"));
const findChrome = () => [process.env.FOOD_CHROME, "C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
  path.join(os.homedir(), "AppData/Local/Google/Chrome/Application/chrome.exe"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome", "/usr/bin/chromium"].find((x) => x && fs.existsSync(x)) ?? null;

/** one row per tool: [name, version or what to do]. A value starting with "THIẾU" makes the exit code 1. */
export const doctorRows = (root = ROOT) => {
  const pkg = path.join(root, "package.json");
  const rows = [["Node", process.version], ["npm package", fs.existsSync(pkg) ? readJson(pkg).name : "THIẾU package.json"]];
  if (!fs.existsSync(path.join(root, "node_modules"))) rows.push(["node_modules", MISSING_NPM]);
  for (const d of NODE_PACKAGES) { const f = path.join(root, "node_modules", d, "package.json"); rows.push([d, fs.existsSync(f) ? readJson(f).version : MISSING_NPM]); }
  const py = tool("python", ["--version"]) ? "python" : tool("python3", ["--version"]) ? "python3" : null;
  rows.push(["Python", py ? tool(py, ["--version"]) : "THIẾU"]);
  if (py) for (const m of ["numpy", "scipy", "PIL"]) { const r = spawnSync(py, ["-c", `import ${m};print(${m}.__version__)`], { encoding: "utf8" }); rows.push([`  ${m}`, r.status === 0 ? r.stdout.trim() : "THIẾU (pip install numpy scipy pillow)"]); }
  rows.push(["ffmpeg", tool("ffmpeg") ?? "THIẾU"], ["ffprobe", tool("ffprobe") ?? "THIẾU"]);
  // Blender renders the final picture (film.mjs guide --quality final): the binary and its version line
  const bl = findBlender(process.env.BLENDER_EXE);
  rows.push(["Blender", bl ? `${tool(bl, ["--version"]) ?? "không chạy được --version"} (${bl})` : "THIẾU (đặt BLENDER_EXE hoặc cài vào D:\\app\\blender.exe)"]);
  rows.push(["Chrome", findChrome() ?? "không thấy: Remotion sẽ tự tải headless shell (đặt FOOD_CHROME để chỉ định)"],
    ["Thư mục tạm", process.env.REMOTION_TMP || path.join(root, ".cache", "remotion-tmp")],
    ["ELEVENLABS_API_KEY", process.env.ELEVENLABS_API_KEY ? "đã đặt (không hiển thị)" : "CHƯA đặt"],
    ["ELEVENLABS_VOICE_ID", process.env.ELEVENLABS_VOICE_ID ? "đã đặt" : "chưa đặt (dùng voiceId trong episode.json)"]);
  return rows;
};

/** prints the report; returns the exit code (1 when something is missing) */
export const doctor = (root = ROOT) => {
  const rows = doctorRows(root), w = Math.max(...rows.map((r) => r[0].length));
  for (const [k, v] of rows) console.log(`${k.padEnd(w)}  ${v}`);
  const free = fs.statfsSync ? (() => { const s = fs.statfsSync(root); return `${((s.bavail * s.bsize) / 2 ** 30).toFixed(0)} GB trống`; })() : "?";
  console.log(`${"Ổ đĩa dự án".padEnd(w)}  ${free}`);
  const miss = rows.filter((r) => String(r[1]).startsWith("THIẾU"));
  if (miss.some((r) => r[1] === MISSING_NPM)) console.log(`\nTHIẾU gói Node: chạy npm install trong ${root}`);
  return miss.length ? 1 : 0;
};
