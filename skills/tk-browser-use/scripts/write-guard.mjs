#!/usr/bin/env node
/** Block data-changing requests inside an open playwright-cli session's own daemon, where the handler outlives this command. */
import { spawnSync } from 'node:child_process';
import { parseArgs } from 'node:util';

const HELP = `사용법: node write-guard.mjs <install | status | remove> --session <이름> [옵션]

이미 열려 있는 playwright-cli 세션의 상주 프로세스에 요청 차단을 설치합니다. 세션을 연 작업 폴더에서
실행합니다. GET, HEAD, OPTIONS를 뺀 모든 요청을 거부하고 method와 경로별 건수를 셉니다.
이 명령이나 화면 조작 명령이 강제 종료되어도 차단은 세션에 남습니다.

  install   차단을 설치합니다. 다시 실행하면 빈틈없이 규칙을 바꾸고 건수를 0으로 되돌립니다.
  status    건수(denied, allowed, mocked)와 붙잡고 있는 요청 수(holding)를 출력합니다.
  remove    차단을 풀고 붙잡고 있던 요청을 취소합니다.

  --allow '<METHOD> <경로>'   서버로 보낼 요청. 경로는 /api/login 또는 http://localhost:3000/api/login 형식이며
                              정확히 같아야 합니다. origin을 빼면 모든 origin에 적용됩니다. 반복할 수 있습니다.
  --mock '<JSON>'             가짜 응답. {"method":"POST","path":"/api/save","status":200,"delay_ms":3000,"body":{}}
                              status, delay_ms, body는 생략할 수 있습니다. 반복할 수 있습니다.

탭이나 세션을 닫기 전에 remove를 실행합니다. 붙잡고 있는 keepalive 요청은 탭이 닫힐 때 서버로 전송될 수
있습니다.

한계: SharedWorker가 보내는 요청, 웹소켓 메시지, 허용한 요청이 리디렉션된 뒤의 요청, 설치한 다음에 추가한
route가 처리한 요청은 막지 못합니다. 다른 route는 먼저 설치합니다.
`;

function fail(message) {
  console.error(`write-guard: ${message}`);
  process.exit(2);
}

// The functions below run inside the session daemon, so they use only their arguments.
async function install(page, rules) {
  const context = page.context();
  const installed = context.__tigerkitWriteGuard;
  if (installed) {
    Object.assign(installed, { rules, counts: { denied: {}, allowed: {}, mocked: {} } });
    return;
  }
  const guard = { rules, counts: { denied: {}, allowed: {}, mocked: {} }, holding: new Set(), deciding: new Set() };
  const decide = async route => {
    try {
      const request = route.request();
      const method = request.method();
      if (['GET', 'HEAD', 'OPTIONS'].includes(method)) return await route.fallback();
      const { origin, pathname } = new URL(request.url());
      const rule = guard.rules.find(item => item.method === method && [pathname, origin + pathname].includes(item.path));
      const counts = guard.counts[rule?.action ?? 'denied'];
      const name = `${method} ${origin}${pathname}`;
      counts[name] = (counts[name] ?? 0) + 1;
      if (!rule) return await route.abort('blockedbyclient');
      if (rule.action === 'allowed') return await route.fallback();
      // A held beacon outlives its page and reaches the server when the tab closes; it has no response to delay.
      const removed = rule.delay_ms > 0 && request.resourceType() !== 'ping' && await new Promise(resolve => {
        const release = value => {
          clearTimeout(timer);
          guard.holding.delete(release);
          resolve(value);
        };
        const timer = setTimeout(() => release(false), rule.delay_ms);
        guard.holding.add(release);
      });
      if (removed) return await route.abort('blockedbyclient');
      await route.fulfill({ status: rule.status, contentType: rule.contentType, body: rule.body });
    } catch {
      // The page may be gone; a request left undecided would stay paused.
      await route.abort('blockedbyclient').catch(() => {});
    }
  };
  guard.handler = route => {
    const decided = decide(route).finally(() => guard.deciding.delete(decided));
    guard.deciding.add(decided);
    return decided;
  };
  await context.route('**/*', guard.handler);
  context.__tigerkitWriteGuard = guard;
}

async function status(page) {
  const context = page.context();
  const guard = context.__tigerkitWriteGuard;
  if (!guard) return { installed: false };
  return { installed: true, ...guard.counts, holding: guard.holding.size, service_workers: context.serviceWorkers().length };
}

async function remove(page) {
  const context = page.context();
  const guard = context.__tigerkitWriteGuard;
  if (!guard) return;
  for (const release of [...guard.holding]) release(true);
  // Unrouting first would send the requests whose abort has not been delivered yet.
  await Promise.all(guard.deciding);
  await context.unroute('**/*', guard.handler);
  delete context.__tigerkitWriteGuard;
}

function target(method, path) {
  if (!/^[A-Z]+$/.test(method ?? '') || !/^(https?:\/\/[^/?#]+)?\/[^?#\s]*$/.test(path ?? '')) {
    fail(`METHOD와 물음표 없는 정확한 경로가 필요합니다: ${method} ${path}`);
  }
  return { method, path };
}

function mock(text) {
  let rule;
  try {
    rule = JSON.parse(text);
  } catch {
    fail('--mock은 JSON 객체여야 합니다');
  }
  const { method, path, status = 200, delay_ms = 0, body = '', ...unknown } = rule ?? {};
  if (Object.keys(unknown).length) fail(`--mock에 모르는 항목이 있습니다: ${Object.keys(unknown).join(', ')}`);
  if (!Number.isInteger(status) || status < 200 || status > 599) fail('status는 200~599 정수여야 합니다');
  if (!Number.isInteger(delay_ms) || delay_ms < 0) fail('delay_ms는 0 이상 정수여야 합니다');
  const json = typeof body !== 'string';
  return {
    ...target(method, path), action: 'mocked', status, delay_ms,
    contentType: json ? 'application/json' : 'text/plain', body: json ? JSON.stringify(body) : body,
  };
}

function options() {
  try {
    return parseArgs({
      allowPositionals: true,
      options: {
        help: { type: 'boolean', short: 'h' }, session: { type: 'string' },
        allow: { type: 'string', multiple: true, default: [] }, mock: { type: 'string', multiple: true, default: [] },
      },
    });
  } catch (error) {
    return fail(error.message);
  }
}

function cli(args) {
  const done = spawnSync('playwright-cli', args, { encoding: 'utf8' });
  if (done.error) fail(`playwright-cli를 실행하지 못했습니다: ${done.error.code}`);
  if (done.status !== 0) fail(`playwright-cli 실패(${done.status}): ${(done.stdout + done.stderr).trim()}`);
  return JSON.parse(done.stdout.trim() || 'null');
}

const { values, positionals: [command, ...rest] } = options();
if (values.help) {
  console.log(HELP);
  process.exit(0);
}
const action = { install, status, remove }[command];
if (!action || rest.length || !values.session) fail('install, status, remove 중 하나와 --session이 필요합니다. --help를 확인합니다');
if (command !== 'install' && values.allow.length + values.mock.length) fail('--allow와 --mock은 install에만 씁니다');
const rules = [
  ...values.allow.map(text => ({ ...target(...text.split(' ')), action: 'allowed' })),
  ...values.mock.map(mock),
];
const session = cli(['list', '--json']).browsers.find(({ name }) => name === values.session);
if (session?.status !== 'open' || session.attached) fail(`이 폴더에서 직접 연 세션이 아닙니다: ${values.session}`);
const run = code => cli([`-s=${values.session}`, '--raw', 'run-code', code]);
if (command !== 'status') run(`async page => (${action})(page, ${JSON.stringify(rules)})`);
console.log(JSON.stringify(run(`async page => (${status})(page)`), null, 2));
