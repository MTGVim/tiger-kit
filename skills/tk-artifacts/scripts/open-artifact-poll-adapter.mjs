#!/usr/bin/env node
// Experimental Open Artifact polling adapter for noninteractive Claude Agent SDK sessions.
// Internal API structure observed in 0.19.3 and 0.20.0; verify actual delivery before relying on it.
// Usage: node open-artifact-poll-adapter.mjs [workspace] [maxMs]
import { readFileSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';

const session = process.env.CLAUDE_CODE_SESSION_ID;
const maxMs = Number(process.argv[3] || 55 * 60 * 1000);
if (!session || !Number.isFinite(maxMs) || maxMs <= 0) {
  console.error('A session ID and positive finite timeout are required');
  process.exit(2);
}
const daemon = JSON.parse(readFileSync(join(homedir(), '.agents/open-artifact/daemon.json'), 'utf8'));
const url = new URL(daemon.url);
if (!['http:', 'https:'].includes(url.protocol) || !['localhost', '127.0.0.1', '[::1]'].includes(url.hostname) || url.username || url.password || !daemon.token) {
  console.error('Invalid loopback daemon configuration');
  process.exit(2);
}
const who = { session, workspace: process.argv[2] || process.cwd() };
const headers = {
  Authorization: `Bearer ${daemon.token}`,
  'Content-Type': 'application/json',
  'X-Open-Artifact-Harness': 'claude-code',
};
const post = async (name, body) => {
  const res = await fetch(new URL('/api/open-artifact.' + name, url), {
    method: 'POST', headers, body: JSON.stringify(body), redirect: 'error',
    signal: AbortSignal.timeout(19000),
  });
  return [res.status, await res.json().catch(() => null)];
};
const deadline = Date.now() + maxMs;
const [attached] = await post('session.attach', who);
if (attached !== 200) { console.error('attach failed', attached); process.exit(1); }
console.log('attached');
try {
  while (Date.now() < deadline) {
    const [status, res] = await post('session.wait', { ...who, timeoutMs: Math.min(15000, deadline - Date.now()) });
    if (status !== 200) { console.error('wait failed', status); process.exitCode = 1; break; }
    const messages = res?.messages ?? [];
    if (messages.length) {
      for (const m of messages) console.log('---\n' + (m.text ?? JSON.stringify(m)));
      break;
    }
  }
  if (Date.now() >= deadline) console.log('timeout, no messages');
} finally {
  await post('session.detach', who).catch(() => {});
}
