#!/usr/bin/env node
// DheeneX server agent. Node 20+, no npm packages.
//
// Every INTERVAL seconds it sends this server's metrics to the DheeneX API (POST /agent/report) and asks for a job
// (GET /agent/jobs). A job is one of three fixed actions, mapped to fixed local scripts with checked arguments:
//   DEPLOY   {version, strategy, targetColor} -> actions/deploy.sh <version> <BLUE|GREEN> <strategy>
//   ROLLBACK {toColor}                        -> actions/rollback.sh <BLUE|GREEN>
//   RESTART  {service}                        -> actions/restart.sh <server|admin|site>
// The agent never runs text sent by the server: anything else is refused.
//
// Usage: node dheenex-agent.mjs [--once] [--dry-run] [--config /etc/dheenex-agent.env]
//   --once     one report (and one job poll), then exit
//   --dry-run  print the report, list queued jobs without taking them, run nothing
// See README.md.

import { readFileSync, existsSync } from 'node:fs';
import { execFile, spawn } from 'node:child_process';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const AGENT_VERSION = '1.0.0';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const ACTIONS_DIR = path.join(HERE, 'actions');

export const VERSION_RE = /^[A-Za-z0-9._-]{1,64}$/;
export const COLORS = ['BLUE', 'GREEN'];
export const STRATEGIES = ['BLUE_GREEN', 'ROLLING', 'RECREATE'];
export const SERVICES = ['server', 'admin', 'site'];
const JOB_TIMEOUT_MS = 30 * 60_000;
const CHUNK_MAX = 60_000;

/* ───────────── Config ───────────── */

export function parseEnvFile(text) {
  const out = {};
  for (const raw of text.split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || line.startsWith('#')) continue;
    const m = /^([A-Z_][A-Z0-9_]*)\s*=\s*(.*)$/.exec(line);
    if (!m) continue;
    let v = m[2].trim();
    if ((v.startsWith('"') && v.endsWith('"')) || (v.startsWith("'") && v.endsWith("'"))) v = v.slice(1, -1);
    out[m[1]] = v;
  }
  return out;
}

function loadConfig(argv) {
  const i = argv.indexOf('--config');
  const file = i >= 0 ? argv[i + 1] : process.env.DHEENEX_AGENT_CONFIG || '/etc/dheenex-agent.env';
  const fromFile = file && existsSync(file) ? parseEnvFile(readFileSync(file, 'utf8')) : {};
  const get = (k, d) => process.env[k] ?? fromFile[k] ?? d;
  const cfg = {
    apiUrl: String(get('API_URL', '')).replace(/\/+$/, ''),
    token: String(get('AGENT_TOKEN', '')),
    interval: Math.max(10, Math.min(600, parseInt(get('INTERVAL', '30'), 10) || 30)),
    stateDir: String(get('STATE_DIR', '/opt/dheenex-agent/state')),
    once: argv.includes('--once'),
    dryRun: argv.includes('--dry-run'),
    configFile: file,
  };
  if (!cfg.apiUrl || !cfg.token) throw new Error(`API_URL and AGENT_TOKEN are required (config: ${file})`);
  const u = new URL(cfg.apiUrl);
  const local = ['localhost', '127.0.0.1', '[::1]'].includes(u.hostname);
  // The token travels in a header: never over plain HTTP to another machine
  if (u.protocol !== 'https:' && !local && get('ALLOW_HTTP', '') !== '1') throw new Error('API_URL must use https:// (set ALLOW_HTTP=1 only on a private network)');
  return cfg;
}

/* ───────────── Metrics ───────────── */

function run(cmd, args, timeoutMs = 20_000) {
  return new Promise((resolve) => {
    execFile(cmd, args, { timeout: timeoutMs, maxBuffer: 8 * 1024 * 1024, windowsHide: true }, (err, stdout) => {
      resolve(err ? null : String(stdout));
    });
  });
}

function cpuTimes() {
  let idle = 0, total = 0;
  for (const c of os.cpus()) {
    for (const v of Object.values(c.times)) total += v;
    idle += c.times.idle;
  }
  return { idle, total };
}

function readNet() {
  try {
    const text = readFileSync('/proc/net/dev', 'utf8');
    let rx = 0, tx = 0;
    for (const line of text.split('\n').slice(2)) {
      const m = /^\s*([^:]+):\s*(.*)$/.exec(line);
      if (!m) continue;
      const name = m[1].trim();
      if (name === 'lo' || name.startsWith('veth') || name.startsWith('docker') || name.startsWith('br-')) continue;
      const f = m[2].trim().split(/\s+/).map(Number);
      rx += f[0] || 0;
      tx += f[8] || 0;
    }
    return { rx, tx, at: Date.now() };
  } catch {
    return null; // not Linux
  }
}

function memoryMb() {
  const totalMb = os.totalmem() / 1048576;
  try {
    // MemAvailable counts reclaimable cache as free, unlike os.freemem()
    const m = /MemAvailable:\s+(\d+) kB/.exec(readFileSync('/proc/meminfo', 'utf8'));
    if (m) return { total: round(totalMb), used: round(Math.max(0, totalMb - Number(m[1]) / 1024)) };
  } catch { /* not Linux */ }
  return { total: round(totalMb), used: round(Math.max(0, totalMb - os.freemem() / 1048576)) };
}

const round = (n, d = 1) => Math.round(n * 10 ** d) / 10 ** d;
const SKIP_FS = /^(tmpfs|devtmpfs|overlay|shm|squashfs|udev|none|efivarfs)$/;

export function parseDf(text) {
  if (!text) return [];
  const out = [];
  for (const line of text.trim().split('\n').slice(1)) {
    const f = line.trim().split(/\s+/);
    if (f.length < 6) continue;
    const [fs, blocks, used] = f;
    const mount = f.slice(5).join(' ');
    if (SKIP_FS.test(fs) || /^\/(proc|sys|dev|run|snap|boot\/efi)\b/.test(mount)) continue;
    const total = Number(blocks) / 1048576;
    if (!Number.isFinite(total) || total < 0.1) continue;
    out.push({ mount: mount.slice(0, 255), total: round(total, 2), used: round(Math.min(Number(used) / 1048576, total), 2) });
  }
  return out.slice(0, 32);
}

const UNIT = { b: 1 / 1048576, kb: 1 / 1024, kib: 1 / 1024, mb: 1, mib: 1, gb: 1024, gib: 1024, tb: 1048576, tib: 1048576 };
export function sizeToMb(s) {
  const m = /^([\d.]+)\s*([a-z]+)$/i.exec(String(s || '').trim());
  if (!m) return null;
  const f = UNIT[m[2].toLowerCase()];
  return f ? round(Number(m[1]) * f) : null;
}

async function containers() {
  const ps = await run('docker', ['ps', '-a', '--format', '{{json .}}']);
  if (ps === null) return [];
  const rows = ps.trim().split('\n').filter(Boolean).map((l) => { try { return JSON.parse(l); } catch { return null; } }).filter(Boolean).slice(0, 200);
  const stats = await run('docker', ['stats', '--no-stream', '--format', '{{json .}}'], 30_000);
  const byName = new Map();
  for (const l of (stats || '').trim().split('\n').filter(Boolean)) {
    try { const s = JSON.parse(l); byName.set(s.Name, s); } catch { /* skip */ }
  }
  const restarts = new Map();
  if (rows.length) {
    const ins = await run('docker', ['inspect', '--format', '{{.Name}} {{.RestartCount}}', ...rows.map((r) => r.ID)]);
    for (const l of (ins || '').trim().split('\n')) {
      const [n, c] = l.trim().split(' ');
      if (n) restarts.set(n.replace(/^\//, ''), Number(c) || 0);
    }
  }
  return rows.map((r) => {
    const name = String(r.Names || '').split(',')[0].slice(0, 128) || String(r.ID).slice(0, 12);
    const s = byName.get(name);
    const cpu = s ? parseFloat(String(s.CPUPerc).replace('%', '')) : NaN;
    return {
      name,
      image: String(r.Image || '').slice(0, 255) || null,
      state: String(r.State || 'unknown').toLowerCase().replace(/[^a-z]/g, '').slice(0, 32) || 'unknown',
      status: String(r.Status || '').slice(0, 128) || null,
      cpuPercent: Number.isFinite(cpu) ? round(Math.min(cpu, 100000)) : null,
      memMb: s ? sizeToMb(String(s.MemUsage).split('/')[0]) : null,
      restartCount: restarts.get(name) ?? null,
    };
  });
}

async function processes() {
  const out = await run('ps', ['-eo', 'comm=,%cpu=,rss=', '--sort=-%cpu']);
  if (!out) return undefined;
  return out.trim().split('\n').slice(0, 10).map((l) => {
    const f = l.trim().split(/\s+/);
    const rss = Number(f.pop());
    const cpu = Number(f.pop());
    return { name: f.join(' ').slice(0, 128) || '?', cpu: Number.isFinite(cpu) ? Math.min(cpu, 100000) : 0, memMb: Number.isFinite(rss) ? round(rss / 1024) : 0 };
  });
}

function activeColor(stateDir) {
  try {
    const c = readFileSync(path.join(stateDir, 'active-color'), 'utf8').trim();
    return COLORS.includes(c) ? c : undefined;
  } catch {
    return undefined;
  }
}

/** One report. CPU and network are measured over `sampleMs` (or since the previous call). */
let lastCpu = null, lastNet = null;
export async function collect(cfg, sampleMs = 0) {
  if (sampleMs || !lastCpu) {
    lastCpu = cpuTimes();
    lastNet = readNet();
    await new Promise((r) => setTimeout(r, sampleMs || 1000));
  }
  const cpu = cpuTimes();
  const net = readNet();
  const dTotal = cpu.total - lastCpu.total;
  const cpuPercent = dTotal > 0 ? round(Math.min(100, Math.max(0, (1 - (cpu.idle - lastCpu.idle) / dTotal) * 100))) : 0;
  let network;
  if (net && lastNet && net.at > lastNet.at) {
    const secs = (net.at - lastNet.at) / 1000;
    network = { rxKbps: round(Math.max(0, ((net.rx - lastNet.rx) * 8) / 1000 / secs)), txKbps: round(Math.max(0, ((net.tx - lastNet.tx) * 8) / 1000 / secs)) };
  }
  lastCpu = cpu;
  lastNet = net;
  const [df, ctrs, procs] = await Promise.all([run('df', ['-kP']), containers(), processes()]);
  const report = {
    agentVersion: AGENT_VERSION,
    hostname: os.hostname().slice(0, 255),
    os: `${os.type()} ${os.release()} ${os.arch()}`.slice(0, 128),
    uptime: Math.round(os.uptime()),
    cpuPercent,
    memory: memoryMb(),
    disk: parseDf(df),
    loadAvg: os.loadavg().map((n) => round(n, 2)),
    containers: ctrs,
  };
  if (network) report.network = network;
  if (procs) report.processes = procs;
  const color = activeColor(cfg.stateDir);
  if (color) report.activeColor = color;
  return report;
}

/* ───────────── API ───────────── */

async function api(cfg, method, urlPath, body) {
  const res = await fetch(cfg.apiUrl + urlPath, {
    method,
    headers: { Authorization: `Bearer ${cfg.token}`, 'Content-Type': 'application/json', 'User-Agent': `dheenex-agent/${AGENT_VERSION}` },
    body: body === undefined ? undefined : JSON.stringify(body),
    signal: AbortSignal.timeout(20_000),
    redirect: 'error',
  });
  const text = await res.text();
  let data;
  try { data = JSON.parse(text); } catch { data = text; }
  if (!res.ok) throw new Error(`${method} ${urlPath}: HTTP ${res.status} ${typeof data === 'object' ? JSON.stringify(data.message ?? data) : String(data).slice(0, 200)}`);
  return data;
}

/* ───────────── Jobs ───────────── */

/** The script and arguments for a job, or an Error. Only these three actions with checked arguments exist. */
export function commandFor(job) {
  if (!job || typeof job !== 'object' || typeof job.id !== 'string' || !/^[0-9a-f-]{36}$/i.test(job.id)) return new Error('Job has no valid id');
  const p = job.params && typeof job.params === 'object' ? job.params : {};
  switch (job.action) {
    case 'DEPLOY':
      if (!VERSION_RE.test(String(p.version))) return new Error('Refused: version is not valid');
      if (!COLORS.includes(p.targetColor)) return new Error('Refused: target colour is not valid');
      if (!STRATEGIES.includes(p.strategy)) return new Error('Refused: strategy is not valid');
      return { script: 'deploy.sh', args: [p.version, p.targetColor, p.strategy] };
    case 'ROLLBACK':
      if (!COLORS.includes(p.toColor)) return new Error('Refused: colour is not valid');
      return { script: 'rollback.sh', args: [p.toColor] };
    case 'RESTART':
      if (!SERVICES.includes(p.service)) return new Error('Refused: service is not allowed');
      return { script: 'restart.sh', args: [p.service] };
    default:
      return new Error('Refused: unknown action');
  }
}

async function runJob(cfg, job) {
  const cmd = commandFor(job);
  const progress = (status, logChunk, extra = {}) =>
    api(cfg, 'POST', `/agent/jobs/${job.id}/progress`, { status, logChunk, ...extra }).catch((e) => console.error(`[agent] progress: ${e.message}`));
  if (cmd instanceof Error) {
    await progress('FAILED', `[agent] ${cmd.message}\n`);
    return;
  }
  const script = path.join(ACTIONS_DIR, cmd.script);
  await progress('RUNNING', `[agent] ${cmd.script} ${cmd.args.join(' ')}\n`);
  let buf = '';
  let sending = Promise.resolve();
  const flush = () => {
    if (!buf) return sending;
    const chunk = buf.slice(0, CHUNK_MAX);
    buf = buf.slice(CHUNK_MAX);
    sending = sending.then(() => progress('RUNNING', chunk));
    return buf ? flush() : sending;
  };
  const timer = setInterval(flush, 2000);
  const code = await new Promise((resolve) => {
    // Fixed script path, arguments as an array, no shell: nothing from the server is ever parsed as a command
    const child = spawn('/bin/bash', [script, ...cmd.args], {
      cwd: HERE,
      shell: false,
      env: { PATH: process.env.PATH || '/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin', STATE_DIR: cfg.stateDir, HOME: process.env.HOME || '/root', LANG: 'C.UTF-8' },
      stdio: ['ignore', 'pipe', 'pipe'],
    });
    const kill = setTimeout(() => { buf += '\n[agent] timed out after 30 minutes\n'; child.kill('SIGTERM'); }, JOB_TIMEOUT_MS);
    child.stdout.on('data', (d) => { buf += d; });
    child.stderr.on('data', (d) => { buf += d; });
    child.on('error', (e) => { buf += `[agent] ${e.message}\n`; });
    child.on('close', (c) => { clearTimeout(kill); resolve(c ?? 1); });
  });
  clearInterval(timer);
  await flush();
  await sending;
  const color = activeColor(cfg.stateDir);
  await progress(code === 0 ? 'SUCCEEDED' : 'FAILED', `[agent] exit code ${code}\n`, color ? { activeColor: color } : {});
}

/* ───────────── Main loop ───────────── */

let busy = false;
async function tick(cfg) {
  try {
    const report = await collect(cfg, cfg.once ? 1000 : 0);
    if (cfg.dryRun) console.log(JSON.stringify(report, null, 2));
    const r = await api(cfg, 'POST', '/agent/report', report);
    console.log(`[agent] report sent (${report.containers.length} containers, sampled: ${r.sampled})`);
  } catch (e) {
    console.error(`[agent] report failed: ${e.message}`);
  }
  if (busy) return;
  try {
    const { jobs } = await api(cfg, 'GET', cfg.dryRun ? '/agent/jobs?peek=1' : '/agent/jobs');
    for (const job of Array.isArray(jobs) ? jobs : []) {
      if (cfg.dryRun) {
        const cmd = commandFor(job);
        console.log(`[agent] dry run, would ${cmd instanceof Error ? `refuse job ${job.id}: ${cmd.message}` : `run actions/${cmd.script} ${cmd.args.join(' ')}`}`);
        continue;
      }
      // Runs in the background so reports keep flowing during a long deploy; no new job until it ends
      busy = true;
      const done = runJob(cfg, job).catch((e) => console.error(`[agent] job ${job.id}: ${e.message}`)).finally(() => { busy = false; });
      if (cfg.once) await done;
      break;
    }
  } catch (e) {
    console.error(`[agent] jobs failed: ${e.message}`);
  }
}

async function main() {
  const cfg = loadConfig(process.argv.slice(2));
  console.log(`[agent] DheeneX agent ${AGENT_VERSION} → ${cfg.apiUrl} every ${cfg.interval}s${cfg.dryRun ? ' (dry run)' : ''}`);
  if (cfg.once) {
    await tick(cfg);
    return;
  }
  for (;;) {
    const started = Date.now();
    await tick(cfg);
    // A little jitter so many agents do not report in the same second
    const wait = cfg.interval * 1000 - (Date.now() - started) + Math.floor(Math.random() * 2000);
    await new Promise((r) => setTimeout(r, Math.max(1000, wait)));
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch((e) => {
    console.error(`[agent] ${e.message}`);
    process.exit(1);
  });
}
