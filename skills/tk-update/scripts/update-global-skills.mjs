import { execFileSync, spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { cpSync, existsSync, lstatSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, realpathSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { homedir, tmpdir } from 'node:os';
import { delimiter, dirname, join, resolve } from 'node:path';
import { createInterface } from 'node:readline';
import { pathToFileURL } from 'node:url';
import { isDeepStrictEqual, stripVTControlCharacters } from 'node:util';

const home = homedir();
// An older launcher may load this file after updating itself in the same run.
const tigerkitOnly = process.argv[2] !== '--all';
const state = resolve(process.env.XDG_STATE_HOME || join(home, '.local', 'state'));
const lockPath = process.env.XDG_STATE_HOME
    ? join(state, 'skills', '.skill-lock.json')
    : join(home, '.agents', '.skill-lock.json');

const audioSkills = new Set(['tk-tts', 'tk-music', 'tk-sfx']);
const tigerKitSources = new Set(['MTGVim/tiger-kit', 'https://github.com/MTGVim/tiger-kit']);
const replacements = { 'tk-pr-media': 'tk-pr-open' };
const audioInstallCommand = 'uv tool install git+https://github.com/MTGVim/tiger-audio --python 3.12';

const routineUpdateOutput = [
    /^\s*$/,
    /^│$/,
    /^Checking for skill updates…$/,
    /^Fetching \d+ sources?…$/,
    /^Checking skills from source: /,
    /^Found \d+ global update\(s\)$/,
    /^(?:[◒◐◓◑◇]  (?:Downloading \d+ sources?…\.*|Downloaded \d+ sources?))+$/,
    /^Updating .+…$/,
    /^  ✓ Updated /,
    /^  (?:1 new skill|\d+ new skills) available from /,
    /^    Tip: To install new skills, run npx skills update -g --discover$/,
];

function readLock() {
    try {
        return JSON.parse(readFileSync(lockPath, 'utf8')).skills ?? {};
    } catch (error) {
        if (error.code === 'ENOENT') return {};
        throw error;
    }
}

function findCli() {
    return (process.env.PATH ?? '').split(delimiter).map((dir) => resolve(dir, 'skills')).find(existsSync);
}

function loadCli(cli) {
    const require = createRequire(realpathSync(cli));
    return import(pathToFileURL(require.resolve('skills')).href);
}

async function runUpdate(cli) {
    const args = ['update', '-g'];
    if (tigerkitOnly) args.push('--source', 'MTGVim/tiger-kit');
    const child = spawn(cli, args, {
        stdio: ['ignore', 'pipe', tigerkitOnly ? 'pipe' : 'inherit'],
        env: { ...process.env, NO_COLOR: '1' },
    });
    // Held back until main() knows whether a security audit block left anything outdated.
    let errors = '';
    child.stderr?.setEncoding('utf8').on('data', (chunk) => { errors += chunk; });
    const exited = new Promise((done) => {
        child.once('error', (error) => done({ error }));
        child.once('close', (status) => done({ status: status ?? 1 }));
    });
    // The CLI has no structured update result. Accept only complete deletion blocks.
    const candidates = new Map();
    let block;
    for await (const raw of createInterface({ input: child.stdout, crlfDelay: Infinity })) {
        const line = stripVTControlCharacters(raw);
        const endsDeletionBlock = block && line === 'Skipping deletion in non-interactive mode.';
        const updated = /^✓ Updated (\d+) skill\(s\)$/.exec(line);
        if (updated) {
            console.log(`  스킬 ${updated[1]}개를 갱신했습니다.`);
        } else if (line === '✓ All global skills are up to date') {
            console.log(tigerkitOnly
                ? '  TigerKit 스킬이 모두 최신 상태입니다.'
                : '  전역 스킬이 모두 최신 상태입니다.');
        } else if (!endsDeletionBlock && !routineUpdateOutput.some((pattern) => pattern.test(line))) {
            console.log(line);
        }
        const warning = /^Warning: The following skills from (.+) appear to have been deleted upstream:$/.exec(line);
        if (warning) {
            block = { source: warning[1], names: [] };
        } else if (block && line.startsWith('  • ')) {
            block.names.push(line.slice(4));
        } else {
            if (endsDeletionBlock) {
                for (const name of block.names) {
                    if (!candidates.has(name)) candidates.set(name, new Set());
                    candidates.get(name).add(block.source);
                }
            }
            block = undefined;
        }
    }
    const { status, error } = await exited;
    if (error) throw error;
    return { status, candidates, errors };
}

function folderName(name) {
    return name.toLowerCase().replace(/[^a-z0-9._]+/g, '-')
        .replace(/^[.-]+|[.-]+$/g, '').slice(0, 255) || 'unnamed-skill';
}

function installedPaths(roots, folder) {
    const paths = new Set();
    for (const root of roots) {
        try {
            const path = join(realpathSync(root), folder);
            lstatSync(path);
            paths.add(path);
        } catch (error) {
            if (error.code !== 'ENOENT') throw error;
        }
    }
    return [...paths].sort();
}

function matches(entry, sources) {
    return entry && (sources.has(entry.source) || sources.has(entry.sourceBaseUrl));
}

function isTigerKitEntry(entry) {
    if (!entry) return false;
    const githubHttps = /^(?:https?:\/\/)?(?:www\.)?github\.com\/mtgvim\/tiger-kit(?:\.git)?\/?$/i;
    const githubSsh = /^(?:git@github\.com:|ssh:\/\/git@(?:github\.com(?::22)?|ssh\.github\.com:443)\/)mtgvim\/tiger-kit(?:\.git)?\/?$/i;
    return [entry.source, entry.sourceUrl, entry.sourceBaseUrl]
        .some((source) => typeof source === 'string' && (githubHttps.test(source) || githubSsh.test(source)))
        || ((!entry.sourceType || entry.sourceType === 'github')
            && typeof entry.source === 'string' && entry.source.toLowerCase() === 'mtgvim/tiger-kit');
}

function tigerKitSnapshot() {
    const lock = statSync(lockPath, { bigint: true, throwIfNoEntry: false });
    const stamp = lock && [lock.dev, lock.ino, lock.mtimeNs, lock.ctimeNs].join(':');
    const skills = Object.fromEntries(Object.entries(readLock())
        .filter(([name, entry]) => /^tk-[a-z0-9-]+$/.test(name) && isTigerKitEntry(entry))
        .map(([name, { skillFolderHash }]) => [
            name, typeof skillFolderHash === 'string' && /^(?:[0-9a-f]{40}|[0-9a-f]{64})$/i.test(skillFolderHash)
                ? skillFolderHash.toLowerCase() : null,
        ]));
    return { stamp, skills };
}

function summarizeTigerKit(before) {
    const after = tigerKitSnapshot();
    const names = Object.keys(after.skills).sort();
    if (!names.length || before.stamp === after.stamp) {
        throw new Error('갱신된 설치 장부의 TigerKit 스킬을 확인할 수 없습니다.');
    }
    const added = names.filter((name) => !Object.hasOwn(before.skills, name));
    // Skills CLI stores either a Git tree SHA-1 or a local folder SHA-256.
    const comparable = names.filter((name) => before.skills[name]
        && before.skills[name].length === after.skills[name]?.length);
    const changed = comparable.filter((name) => before.skills[name] !== after.skills[name]);
    if (added.length) console.log(`  추가 ${added.length}개  ${added.join(', ')}`);
    if (changed.length) console.log(`  변경 ${changed.length}개  ${changed.join(', ')}`);
    if (added.length + comparable.length < names.length) {
        console.log('  설치 장부에서 비교할 수 없는 스킬은 변경 여부를 확인하지 못했습니다.');
    } else if (!added.length && !changed.length) {
        console.log('  추가·변경된 스킬이 없습니다.');
    }
}

// Same hash Git gives the source folder. ponytail: follows symlinks; TigerKit ships none.
function gitTree(dir) {
    const hash = (type, body) => createHash('sha1').update(`${type} ${body.length}\0`).update(body).digest();
    const entries = [];
    for (const name of readdirSync(dir)) {
        if (name === '.DS_Store' || name === '__pycache__') continue;
        const path = join(dir, name);
        const info = statSync(path);
        const id = info.isDirectory() ? gitTree(path) : hash('blob', readFileSync(path));
        if (!id) continue;
        const mode = info.isDirectory() ? '40000' : info.mode & 0o100 ? '100755' : '100644';
        entries.push({ key: Buffer.from(info.isDirectory() ? `${name}/` : name), body: [Buffer.from(`${mode} ${name}\0`), id] });
    }
    entries.sort((a, b) => Buffer.compare(a.key, b.key));
    return entries.length ? hash('tree', Buffer.concat(entries.flatMap((entry) => entry.body))) : undefined;
}

// Real tree hashes on main. The lock can record the previous hash right after a push.
function sourceTigerKit() {
    const dir = mkdtempSync(join(tmpdir(), 'tk-update-'));
    const git = (...args) => execFileSync('git', args, {
        encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'], timeout: 60000,
    });
    try {
        git('clone', '--quiet', '--depth', '1', '--filter=blob:none', '--no-checkout',
            'https://github.com/MTGVim/tiger-kit', dir);
        const trees = Object.fromEntries(git('-C', dir, 'ls-tree', 'HEAD:skills').trim().split('\n')
            .map((line) => /^040000 tree ([0-9a-f]{40})\t(.+)$/.exec(line)).filter(Boolean)
            .map(([, hash, name]) => [name, hash]));
        return { commit: git('-C', dir, 'rev-parse', 'HEAD').trim(), trees };
    } finally {
        rmSync(dir, { recursive: true, force: true });
    }
}

async function compareInstalledTigerKit(source) {
    const lock = Object.entries(readLock()).filter(([, entry]) => isTigerKitEntry(entry))
        .map(([name, entry]) => [name, source
            ? { skillFolderHash: source.trees[name], commit: source.commit } : entry]);
    const known = lock.filter(([, entry]) => /^[0-9a-f]{40}$/i.test(entry.skillFolderHash));
    if (!lock.length) return { lock, known, hosts: [], different: new Set() };
    // The CLI resolves host overrides such as HERMES_HOME. These are the hosts tk-update.sh installs to.
    const { getSupportedAgents } = await loadCli(findCli());
    const hosts = getSupportedAgents().filter(({ id }) => ['codex', 'claude-code', 'hermes-agent'].includes(id))
        .map((agent) => agent.globalSkillsDir);
    if (hosts.length !== 3) throw new Error('Skills CLI에서 호스트의 설치 위치를 찾지 못했습니다.');
    const different = new Set(hosts.filter((host) => !existsSync(host)).map((host) => `${host} (없음)`));
    for (const [name, { skillFolderHash }] of known) {
        for (const host of hosts.filter(existsSync)) {
            const path = join(host, folderName(name));
            if (!existsSync(path)) different.add(`${path} (없음)`);
            else if (gitTree(path)?.toString('hex') !== skillFolderHash.toLowerCase()) different.add(realpathSync(path));
        }
    }
    return { lock, known, hosts, different };
}

function reportInstalledTigerKit({ lock, known, hosts, different }) {
    const commits = [...new Set(known.map(([, { commit }]) => commit?.slice(0, 12) ?? '커밋 기록 없음'))];
    if (!lock.length) return;
    if (known.length < lock.length) {
        console.log(`  설치 장부에 Git 해시가 없는 스킬 ${lock.length - known.length}개는 원본과 대조하지 못했습니다.`);
    }
    if (different.size) {
        console.log(`  ! 원본과 다른 설치본 ${different.size}개 (${commits.join(', ')})`);
        for (const path of different) console.log(`    ${path}`);
        console.log('    직접 고친 내용이 있으면 백업한 뒤 /tk-update force로 다시 설치하세요.');
    } else if (known.length) {
        console.log(`  설치본 대조  호스트 ${hosts.length}곳의 스킬 ${known.length}개가 원본과 같습니다 (${commits.join(', ')}).`);
    }
}

function uniqueName(name, lock) {
    return name !== '*' && Object.keys(lock).every((key) => key === name || folderName(key) !== folderName(name));
}

function audioRetirementBlocker(paths, lock) {
    if (!matches(lock['tk-audio'], tigerKitSources)) {
        return '설치 장부에 TigerKit의 tk-audio가 없습니다. 에이전트에서 /tk-update force로 다시 설치하세요.';
    }
    try {
        const version = execFileSync('tiger-audio', ['--version'], {
            encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'], timeout: 5000,
        });
        const match = /^tiger-audio (\d+)\.(\d+)\.(\d+)\s*$/.exec(version);
        if (!match) {
            return 'tiger-audio --version의 출력에서 버전을 확인할 수 없습니다. 설치에 사용한 도구에서 0.0.3 이상으로 갱신하세요.';
        }
        const [major, minor, patch] = match.slice(1).map(Number);
        if (major === 0 && minor === 0 && patch < 3) {
            return `${version.trim()}를 사용 중입니다. 설치에 사용한 도구에서 0.0.3 이상으로 갱신하세요.`;
        }
    } catch (error) {
        if (error.code === 'ENOENT') {
            return `tiger-audio나 실행에 필요한 프로그램을 찾지 못했습니다. 설치 상태와 PATH를 확인하세요. 처음 설치하려면 다음 터미널 명령을 실행한 뒤 에이전트에서 /tk-update를 호출하세요.\n    ${audioInstallCommand}`;
        }
        return 'tiger-audio --version 실행에 실패했습니다. 터미널에서 명령이 실행되는지 확인한 뒤 에이전트에서 /tk-update를 호출하세요.';
    }
    const incompletePath = paths.find((path) => {
        const replacement = join(dirname(path), 'tk-audio');
        try {
            const manifest = readFileSync(join(replacement, 'SKILL.md'), 'utf8');
            const header = /^---\r?\n(.*?)\r?\n---(?:\r?\n|$)/s.exec(manifest)?.[1];
            return !header?.split(/\r?\n/).includes('name: tk-audio') || [
                'dependencies.json',
                'references/tiger-audio.md',
                'references/tts/workflow.md',
                'references/tts/references/voice-preferences.md',
                'references/tts/references/postprocessing.md',
                'references/tts/scripts/normalize_audio.py',
            ].some((file) => !statSync(join(replacement, file), { throwIfNoEntry: false })?.isFile());
        } catch (error) {
            if (error.code === 'ENOENT' || error.code === 'ENOTDIR') return true;
            throw error;
        }
    });
    if (incompletePath) {
        const replacement = join(dirname(incompletePath), 'tk-audio');
        return `tk-audio 설치 파일이 누락됐거나 올바르지 않습니다 (${JSON.stringify(replacement)}). 에이전트에서 /tk-update force로 다시 설치하세요.`;
    }
}

function fileState(path) {
    const info = lstatSync(path, { bigint: true });
    const state = [info.dev, info.ino, info.mode, info.size, info.mtimeNs, info.ctimeNs].join(':');
    if (!info.isDirectory()) return [path, state];
    return [path, state, readdirSync(path).sort().map((name) => fileState(join(path, name)))];
}

function backupSkill(name, paths) {
    const root = join(state, 'tiger-kit', 'retired-skills');
    mkdirSync(root, { recursive: true, mode: 0o700 });
    const backup = mkdtempSync(join(root, 'backup-'));
    const copies = paths.map((path, index) => ({ path, copy: String(index + 1) }));
    for (const { path, copy } of copies) {
        cpSync(path, join(backup, copy), {
            recursive: true, preserveTimestamps: true, verbatimSymlinks: true, errorOnExist: true, force: false,
        });
    }
    writeFileSync(join(backup, 'restore.json'), JSON.stringify({ name, copies }, null, 2) + '\n');
    console.log(`  ${JSON.stringify(name)} 백업  ${JSON.stringify(backup)}`);
}

async function main() {
    const cli = findCli();
    if (!cli) throw new Error('Skills CLI 실행 파일을 찾을 수 없습니다.');
    if (tigerkitOnly) {
        const help = execFileSync(cli, ['--help'], {
            encoding: 'utf8',
            env: { ...process.env, NO_COLOR: '1' },
        });
        if (!/^\s+--source\s+<source>\s/m.test(stripVTControlCharacters(help))) {
            throw new Error('원본별 갱신을 지원하는 Skills CLI로 업데이트한 후 다시 실행하세요.');
        }
    }
    const before = readLock();
    const { status: updateStatus, candidates, errors } = await runUpdate(cli);
    let status = updateStatus;
    let installed;
    const blocked = status && /\[SKILLS_AUDIT_BLOCKED\].*?skills\.sh: (.+)/.exec(stripVTControlCharacters(errors));
    if (blocked) {
        try {
            const result = await compareInstalledTigerKit(sourceTigerKit());
            // Every skill is already the published version, so the block skipped nothing.
            if (result.known.length && result.known.length === result.lock.length && !result.different.size) {
                installed = result;
            }
        } catch {
            // Without the source to compare with, the block stays a failure.
        }
    }
    if (installed) {
        status = 0;
        console.log(`  ! 보안 검사 경고  ${blocked[1]}  https://skills.sh/MTGVim/tiger-kit`);
        console.log('    설치는 끝났습니다. 설치된 파일은 최신 원본과 같습니다.');
    } else if (errors) {
        process.stderr.write(errors);
    }
    const failed = await retireDeletedSkills(cli, before, status, candidates);
    try {
        reportInstalledTigerKit(installed ?? await compareInstalledTigerKit());
    } catch (error) {
        console.log(`  설치본을 원본과 대조하지 못했습니다. ${error.message}`);
    }
    return failed;
}

async function retireDeletedSkills(cli, before, status, candidates) {
    if (!candidates.size) return status;

    const { getSupportedAgents, removeSkills } = await loadCli(cli);
    const roots = [
        join(home, '.agents', 'skills'),
        ...getSupportedAgents().map((agent) => agent.globalSkillsDir).filter(Boolean),
    ];
    const lock = readLock();
    const available = [];
    for (const [name, sources] of candidates) {
        if (!Object.hasOwn(lock, name) || !matches(lock[name], sources)
            || !isDeepStrictEqual(lock[name], before[name]) || !uniqueName(name, lock)) {
            console.log(`  설치 장부에서 대상을 확인할 수 없어 보존  ${JSON.stringify(name)}`);
            continue;
        }
        available.push({ name, paths: installedPaths(roots, folderName(name)) });
    }
    if (!available.length) return status;
    console.log('\n원본에서 삭제된 전역 스킬');
    let failed = Boolean(status);
    const deferAudio = status || process.env.TIGERKIT_DEFER_AUDIO_RETIREMENT === 'true';
    const deferredAudioSkills = new Map();
    for (const { name, paths } of available) {
        const migratingAudio = audioSkills.has(name) && matches(lock[name], tigerKitSources);
        try {
            const current = readLock();
            const latestPaths = installedPaths(roots, folderName(name));
            if (!isDeepStrictEqual(current[name], lock[name])
                || !uniqueName(name, current) || !isDeepStrictEqual(latestPaths, paths)) {
                throw new Error('확인 이후 설치 대상이 바뀌었습니다.');
            }
            if (migratingAudio) {
                const blocker = deferAudio
                    ? '스킬 또는 오디오 도구 갱신을 확인하지 못했습니다. 앞에 표시된 실패를 해결한 뒤 에이전트에서 /tk-update를 호출하세요.'
                    : audioRetirementBlocker(paths, current);
                if (blocker) {
                    if (!deferredAudioSkills.has(blocker)) deferredAudioSkills.set(blocker, []);
                    deferredAudioSkills.get(blocker).push(name);
                    continue;
                }
            }
            for (const path of paths) console.log(`  설치 경로  ${JSON.stringify(path)}`);
            const original = paths.map(fileState);
            if (paths.length) backupSkill(name, paths);
            const afterBackup = readLock();
            if (!isDeepStrictEqual(afterBackup[name], current[name]) || !uniqueName(name, afterBackup)
                || !isDeepStrictEqual(installedPaths(roots, folderName(name)), paths)
                || !isDeepStrictEqual(paths.map(fileState), original)) {
                throw new Error('백업 중 설치 대상이 바뀌었습니다.');
            }
            if (migratingAudio) {
                const blocker = audioRetirementBlocker(paths, afterBackup);
                if (blocker) throw new Error(blocker);
            }
            const result = await removeSkills([name], { scope: 'global', telemetry: false });
            if (!result.removed.includes(name) || Object.hasOwn(readLock(), name)
                || installedPaths(roots, folderName(name)).length > 0) {
                throw new Error('설치 경로나 설치 장부에 항목이 남아 있습니다.');
            }
            console.log(`  제거 완료  ${JSON.stringify(name)}`);
            if (Object.hasOwn(replacements, name) && matches(lock[name], tigerKitSources)) {
                console.log(`    대신 ${replacements[name]}을 사용하세요.`);
            }
        } catch (error) {
            failed = true;
            console.error(`  제거 실패  ${JSON.stringify(name)} (${error.message})`);
        }
    }
    for (const [blocker, names] of deferredAudioSkills) {
        console.log(`  제거 보류  ${names.join(', ')}\n    ${blocker}`);
    }
    return failed ? 1 : 0;
}

const usage = '사용법: update-global-skills.mjs [--all | --snapshot-tigerkit | --summarize-tigerkit]';

try {
    const args = process.argv.slice(2);
    if (args.includes('--help')) {
        console.log(usage);
    } else if (args.length > 1
        || (args.length && !['--all', '--snapshot-tigerkit', '--summarize-tigerkit'].includes(args[0]))) {
        throw new Error(`알 수 없는 인자 ${args.join(' ')}\n${usage}`);
    } else if (process.argv[2] === '--snapshot-tigerkit') {
        console.log(JSON.stringify(tigerKitSnapshot()));
    } else if (process.argv[2] === '--summarize-tigerkit') {
        summarizeTigerKit(JSON.parse(readFileSync(0, 'utf8')));
    } else {
        process.exitCode = await main();
    }
} catch (error) {
    console.error(`전역 스킬 갱신 실패  ${error.message}`);
    process.exitCode = 1;
}
