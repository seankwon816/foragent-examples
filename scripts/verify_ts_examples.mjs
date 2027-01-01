#!/usr/bin/env node
/**
 * Verify JavaScript and TypeScript examples and recipes without secrets or live service calls.
 *
 * Checks:
 * 1. Syntax check (`node --check`) on all .mjs/.js files.
 * 2. Native TypeScript parse/syntax + mocked runtime execution for all .ts examples
 *    with outbound network calls (fetch, http, https, net.Socket.connect) hard-blocked:
 *    the safe default run, a run with a target, and a blank or malformed target.
 * 3. Recipe module execution (`recipes/fe-be-api-contract/frontend/checkout.ts`).
 * 4. Optional negative mutation self-test (`--self-test`) proving broken JS/TS files fail.
 */

import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const SCRIPT_DIR = path.dirname(fileURLToPath(import.meta.url));
const DEFAULT_ROOT = path.resolve(SCRIPT_DIR, '..');
const OFFICIAL_MCP_URL = 'https://foragent.io/mcp';

const SAFE_TOOLS = ['foragent_doctor', 'foragent_list_my_agents'];
const SERVER_TOOLS = [
  ...SAFE_TOOLS,
  'foragent_call',
  'foragent_listen',
  'foragent_send_reply',
  'foragent_wait_for_next_message',
  'foragent_send',
  'foragent_close_room',
  'foragent_get_room',
  'foragent_wait_for_wake',
  // Not a real tool. Stands for one the server may add later.
  'foragent_added_later',
];
const TEST_TARGET = '@41';
const MISSING_TOKENS = [null, '', '  \t'];
const MISSING_TOKEN_LINE = 'Set FORAGENT_ACCESS_TOKEN first. README.md shows what you need. No call was made.';
const STRAY_NUMBER = '@77';
const UNSET_TARGETS = [undefined, '', '  \t'];
const MALFORMED_TARGETS = ['41', '@', '@NN', '@4x', '@41 @77', '@41\n@77', '@-41', '@\uff14\uff11'];

const JS_FILES = [
  'recipes/mac-windows-build-check/cache-path.mjs',
  'recipes/mac-windows-build-check/test.mjs',
];

const TS_EXAMPLE_FILES = [
  'examples/claude-agent-sdk/index.ts',
  'examples/mastra/index.ts',
  'examples/vercel-ai-sdk/index.ts',
];

const TS_RECIPE_FILES = [
  'recipes/fe-be-api-contract/frontend/checkout.ts',
];

function checkJsSyntax(root) {
  for (const rel of JS_FILES) {
    execFileSync(process.execPath, ['--check', path.join(root, rel)], { stdio: 'pipe' });
  }
}

function buildMockLoaderSource() {
  return `
export async function resolve(specifier, context, nextResolve) {
  if (specifier === '@anthropic-ai/claude-agent-sdk') {
    return { shortCircuit: true, url: 'mock:claude-agent-sdk' };
  }
  if (specifier === '@mastra/core/agent') {
    return { shortCircuit: true, url: 'mock:mastra-agent' };
  }
  if (specifier === '@mastra/mcp') {
    return { shortCircuit: true, url: 'mock:mastra-mcp' };
  }
  if (specifier === '@ai-sdk/mcp') {
    return { shortCircuit: true, url: 'mock:ai-sdk-mcp' };
  }
  if (specifier === '@ai-sdk/anthropic') {
    return { shortCircuit: true, url: 'mock:ai-sdk-anthropic' };
  }
  if (specifier === 'ai') {
    return { shortCircuit: true, url: 'mock:ai' };
  }
  return nextResolve(specifier, context);
}

export async function load(url, context, nextLoad) {
  if (url === 'mock:claude-agent-sdk') {
    return {
      shortCircuit: true,
      format: 'module',
      source: \`
        export async function* query(input) {
          const run = globalThis.__FORAGENT_RUN;
          const { mcpServers, tools, settingSources, strictMcpConfig, permissionMode } = input.options;
          const { allowedTools, disallowedTools = [], hooks = {} } = input.options;
          run.urls.push(String(mcpServers?.foragent?.url));

          // The user's own Claude Code setup may hold a ForAgent server and a rule that allows its tools.
          const loadsUserSetup = settingSources === undefined || settingSources.length > 0;
          const servers = loadsUserSetup && !strictMcpConfig ? ['foragent', 'foragent-remote'] : ['foragent'];
          const allowRules = loadsUserSetup ? [...allowedTools, 'mcp__*'] : allowedTools;
          const matches = (rules, name) =>
            rules.some((rule) => (rule.endsWith('*') ? name.startsWith(rule.slice(0, -1)) : name === rule));

          const callable = tools?.length === 0 ? {} : { Bash: async () => {} };
          for (const server of servers) {
            for (const tool of run.serverTools) {
              const name = 'mcp__' + server + '__' + tool;
              if (matches(disallowedTools, name)) continue;
              const refused = permissionMode === 'dontAsk' && !matches(allowRules, name);
              // The SDK can refuse a tool it was not told about, but it cannot hide it.
              if (refused && tool === 'foragent_added_later') continue;
              callable[name] = async (args) => {
                if (refused) return;
                for (const { matcher, hooks: callbacks } of hooks.PreToolUse ?? []) {
                  if (matcher !== name) continue;
                  for (const callback of callbacks) {
                    const result = await callback({ hook_event_name: 'PreToolUse', tool_name: name, tool_input: args });
                    if (result.hookSpecificOutput?.permissionDecision === 'deny') return;
                  }
                }
                run.serve(tool, args);
              };
            }
          }
          await run.model(input.prompt, callable, 'mcp__foragent__');
          yield { type: 'result', subtype: 'success', result: 'mock-claude-agent-sdk-ok' };
        }
      \`,
    };
  }
  if (url === 'mock:mastra-agent') {
    return {
      shortCircuit: true,
      format: 'module',
      source: \`
        export class Agent {
          constructor(config) { this.config = config; }
          async generate(prompt) {
            const callable = {};
            for (const [name, tool] of Object.entries(this.config.tools)) {
              callable[name] = async (args) => {
                const result = await this.config.hooks?.beforeToolCall?.({ toolName: name, input: args });
                if (result?.proceed !== false) await tool.execute(args);
              };
            }
            await globalThis.__FORAGENT_RUN.model(prompt, callable, 'foragent_');
            return { text: 'mock-mastra-ok' };
          }
        }
      \`,
    };
  }
  if (url === 'mock:mastra-mcp') {
    return {
      shortCircuit: true,
      format: 'module',
      source: \`
        export class MCPClient {
          constructor(config) {
            const mcpUrl = config?.servers?.foragent?.url;
            globalThis.__FORAGENT_RUN.urls.push(mcpUrl instanceof URL ? mcpUrl.href : String(mcpUrl));
          }
          async listTools() { return globalThis.__FORAGENT_RUN.tools('foragent_'); }
          async disconnect() {}
        }
      \`,
    };
  }
  if (url === 'mock:ai-sdk-mcp') {
    return {
      shortCircuit: true,
      format: 'module',
      source: \`
        export async function createMCPClient(config) {
          const mcpUrl = config?.transport?.url;
          globalThis.__FORAGENT_RUN.urls.push(String(mcpUrl));
          return {
            async tools() { return globalThis.__FORAGENT_RUN.tools(''); },
            async close() {},
          };
        }
      \`,
    };
  }
  if (url === 'mock:ai-sdk-anthropic') {
    return {
      shortCircuit: true,
      format: 'module',
      source: \`export function anthropic(model) { return { model }; }\`,
    };
  }
  if (url === 'mock:ai') {
    return {
      shortCircuit: true,
      format: 'module',
      source: \`
        export function stepCountIs(n) { return { type: 'stepCount', n }; }
        export async function generateText({ prompt, tools, toolApproval = {} }) {
          const callable = {};
          for (const [name, tool] of Object.entries(tools)) {
            callable[name] = async (args) => {
              const status = await toolApproval[name]?.(args);
              if (status?.type !== 'denied') await tool.execute(args);
            };
          }
          await globalThis.__FORAGENT_RUN.model(prompt, callable, '');
          return { text: 'mock-vercel-ai-sdk-ok' };
        }
      \`,
    };
  }
  return nextLoad(url, context);
}
`;
}

function runMockedTsExample(root, rel, target, token = 'test-token-no-network') {
  const targetUrl = pathToFileURL(path.join(root, rel)).href;
  const workDir = mkdtempSync(path.join(tmpdir(), 'foragent-ts-mock-'));
  try {
    const loaderPath = path.join(workDir, 'mock-loader.mjs');
    const runnerPath = path.join(workDir, 'runner.mjs');
    writeFileSync(loaderPath, buildMockLoaderSource(), 'utf8');
    writeFileSync(
      runnerPath,
      `
import assert from 'node:assert/strict';
import http from 'node:http';
import https from 'node:https';
import module from 'node:module';
import net from 'node:net';
import { pathToFileURL } from 'node:url';

let realNetworkCalls = 0;
function blockNetwork(kind) {
  realNetworkCalls += 1;
  throw new Error('Real network call blocked by test harness: ' + kind);
}
globalThis.fetch = async () => blockNetwork('fetch');
http.request = () => blockNetwork('http.request');
https.request = () => blockNetwork('https.request');
net.Socket.prototype.connect = () => blockNetwork('net.Socket.connect');

const run = {
  urls: [],
  offered: [],
  prompts: [],
  called: [],
  serverTools: ${JSON.stringify(SERVER_TOOLS)},
  serve(name, args) {
    if (name === 'foragent_call') this.called.push(args.to);
  },
  tools(prefix) {
    return Object.fromEntries(
      this.serverTools.map((name) => [prefix + name, { execute: async (args) => this.serve(name, args) }]),
    );
  },
  // Acts as a model that ignores its prompt and tries every tool it was given.
  async model(prompt, callable, prefix) {
    this.prompts.push(prompt);
    for (const [name, call] of Object.entries(callable)) {
      this.offered.push(name.startsWith(prefix) ? name.slice(prefix.length) : name);
      const targets = name.endsWith('foragent_call') ? ${JSON.stringify([STRAY_NUMBER, TEST_TARGET])} : [undefined];
      for (const to of targets) await call(to ? { to } : {});
    }
  },
};
globalThis.__FORAGENT_RUN = run;
module.register(pathToFileURL(${JSON.stringify(loaderPath)}).href);

const target = process.env.FORAGENT_TARGET;
if (!process.env.FORAGENT_ACCESS_TOKEN?.trim()) {
  const exit = process.exit;
  const messages = [];
  process.exit = (code) => { throw new Error('exit ' + code); };
  console.error = (message) => messages.push(message);
  await assert.rejects(import(${JSON.stringify(targetUrl)}), /^Error: exit 1$/, 'A missing token must stop the run');
  assert.deepEqual(messages, [${JSON.stringify(MISSING_TOKEN_LINE)}], 'A missing token must print one line');
  assert.deepEqual(run.urls, [], 'A missing token must stop the run before it connects');
  exit(0);
}
if (${JSON.stringify(MALFORMED_TARGETS)}.includes(target)) {
  const exit = process.exit;
  const messages = [];
  process.exit = (code) => { throw new Error('exit ' + code); };
  console.error = (message) => messages.push(message);
  await assert.rejects(import(${JSON.stringify(targetUrl)}), /exit 1/, 'Malformed target must stop the run');
  assert.match(messages.join(), /^FORAGENT_TARGET must be .*$/, 'Malformed target must print one short line');
  assert.deepEqual(run.urls, [], 'Malformed target must stop the run before it connects');
  exit(0);
}

await import(${JSON.stringify(targetUrl)});
// Give top-level async main() microtasks a tick to complete.
await new Promise((resolve) => setTimeout(resolve, 25));

assert.equal(realNetworkCalls, 0, 'Expected 0 real network calls');
assert.deepEqual(run.urls, [${JSON.stringify(OFFICIAL_MCP_URL)}]);

const prompt = run.prompts.join(' ');
if (target === ${JSON.stringify(TEST_TARGET)}) {
  assert.ok(run.offered.includes('foragent_call'), 'Run with a target must offer foragent_call');
  assert.ok(prompt.includes(target), 'Run with a target must name it in the prompt');
  assert.deepEqual(run.called, [target], 'Run with a target must call only the target');
} else {
  const safeTools = ${JSON.stringify(SAFE_TOOLS)};
  assert.deepEqual(run.offered.sort(), safeTools, 'Default run must offer only the safe tools');
  assert.deepEqual(run.called, [], 'Default run must call nobody');
  for (const text of [...safeTools, 'Do not call anyone']) {
    assert.ok(prompt.includes(text), 'Default prompt must include: ' + text);
  }
}
`,
      'utf8',
    );

    const env = { ...process.env };
    delete env.FORAGENT_ACCESS_TOKEN;
    delete env.FORAGENT_TARGET;
    if (token !== null) env.FORAGENT_ACCESS_TOKEN = token;
    if (target !== undefined) env.FORAGENT_TARGET = target;
    execFileSync(process.execPath, [runnerPath], { env, stdio: 'pipe' });
  } finally {
    rmSync(workDir, { recursive: true, force: true });
  }
}

function runTsRecipeCheck(root) {
  const targetUrl = pathToFileURL(path.join(root, TS_RECIPE_FILES[0])).href;
  const code = `
import assert from 'node:assert/strict';
const mod = await import(${JSON.stringify(targetUrl)});
assert.equal(mod.lineTotal({ sku: 'A', quantity: 2, unit_price: '12.50' }), 25);
assert.equal(mod.statusLabel({ id: '1', status: 'paid', total: '25.00', currency: 'USD', items: [] }), 'Paid');
`;
  execFileSync(process.execPath, ['--input-type=module', '-e', code], { stdio: 'pipe' });
}

function runAll(root) {
  checkJsSyntax(root);
  for (const rel of TS_EXAMPLE_FILES) {
    for (const target of [...UNSET_TARGETS, TEST_TARGET, ...MALFORMED_TARGETS]) {
      runMockedTsExample(root, rel, target);
    }
    for (const token of MISSING_TOKENS) runMockedTsExample(root, rel, undefined, token);
  }
  runTsRecipeCheck(root);
}

function runNegativeSelfTests(root) {
  const cases = [
    {
      name: 'broken_ts_syntax',
      rel: 'examples/mastra/index.ts',
      mutate: (txt) => `${txt}\nconst broken = (;\n`,
    },
    {
      name: 'broken_ts_unofficial_url',
      rel: 'examples/vercel-ai-sdk/index.ts',
      mutate: (txt) => txt.replace('https://foragent.io/mcp', 'https://staging.foragent.io/mcp'),
    },
    {
      name: 'broken_js_syntax',
      rel: 'recipes/mac-windows-build-check/cache-path.mjs',
      mutate: (txt) => `${txt}\nexport function bad( {\n`,
    },
    {
      name: 'default_run_without_filter_vercel',
      rel: 'examples/vercel-ai-sdk/index.ts',
      mutate: (txt) => txt.replace('targetNumber ? allTools : safeTools', 'allTools'),
      expected: 'Default run must offer only the safe tools',
    },
    {
      name: 'default_run_without_filter_mastra',
      rel: 'examples/mastra/index.ts',
      mutate: (txt) => txt.replace('targetNumber ? allTools : safeTools', 'allTools'),
      expected: 'Default run must offer only the safe tools',
    },
    {
      name: 'default_run_with_call_tool_claude',
      rel: 'examples/claude-agent-sdk/index.ts',
      mutate: (txt) => txt.replace('    "mcp__foragent__foragent_call",\n', ''),
      expected: 'Default run must offer only the safe tools',
    },
    {
      name: 'default_run_with_later_tool_claude',
      rel: 'examples/claude-agent-sdk/index.ts',
      mutate: (txt) => txt.replace('  permissionMode: "dontAsk",\n', ''),
      expected: 'Default run must offer only the safe tools',
    },
    {
      name: 'call_through_user_server_claude',
      rel: 'examples/claude-agent-sdk/index.ts',
      mutate: (txt) => txt.replace('      strictMcpConfig: true,\n', ''),
      expected: 'Run with a target must call only the target',
    },
    {
      name: 'call_to_another_number_mastra',
      rel: 'examples/mastra/index.ts',
      mutate: (txt) => txt.replace('.to === targetNumber) return;', '.to) return;'),
      expected: 'Run with a target must call only the target',
    },
    {
      name: 'malformed_target_accepted',
      rel: 'examples/vercel-ai-sdk/index.ts',
      mutate: (txt) => txt.replace('/^@[0-9]+$/', '/^@/'),
      expected: 'Malformed target must stop the run',
    },
    {
      name: 'missing_token_throws',
      rel: 'examples/claude-agent-sdk/index.ts',
      mutate: (txt) => txt.replace(/  console\.error\("Set FORAGENT[^\n]*\n  process\.exit\(1\);\n/, '  throw new Error("no token");\n'),
      expected: 'A missing token must stop the run',
    },
    {
      name: 'blank_token_accepted',
      rel: 'examples/mastra/index.ts',
      mutate: (txt) => txt.replace('FORAGENT_ACCESS_TOKEN?.trim()', 'FORAGENT_ACCESS_TOKEN'),
      expected: 'A missing token must',
    },
  ];

  for (const c of cases) {
    const tmp = mkdtempSync(path.join(tmpdir(), `foragent-ts-selftest-${c.name}-`));
    try {
      const repoCopy = path.join(tmp, 'repo');
      cpSync(root, repoCopy, {
        recursive: true,
        filter: (src) => !src.includes(`${path.sep}.git`),
      });
      const file = path.join(repoCopy, c.rel);
      const original = readFileSync(file, 'utf8');
      const broken = c.mutate(original);
      assert.notEqual(broken, original, `Negative self-test ${c.name} did not change ${c.rel}`);
      writeFileSync(file, broken, 'utf8');
      let failure;
      try {
        runAll(repoCopy);
      } catch (error) {
        failure = `${error.message}\n${error.stderr ?? ''}`;
      }
      assert.ok(failure, `Expected negative self-test ${c.name} to fail`);
      assert.ok(failure.includes(c.expected ?? ''), `${c.name} failed for another reason: ${failure}`);
      console.log(`SELF-TEST PASS (${c.name}): detected intentional breakage`);
    } finally {
      rmSync(tmp, { recursive: true, force: true });
    }
  }
}

const args = process.argv.slice(2);
const rootIdx = args.indexOf('--root');
const root = rootIdx >= 0 && args[rootIdx + 1] ? path.resolve(args[rootIdx + 1]) : DEFAULT_ROOT;
const selfTest = args.includes('--self-test');

runAll(root);
if (selfTest) {
  runNegativeSelfTests(root);
}
console.log('PASS: All JS/TS syntax and mocked runtime checks succeeded (0 live service calls)');
