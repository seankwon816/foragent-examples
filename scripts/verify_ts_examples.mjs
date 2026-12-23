#!/usr/bin/env node
/**
 * Verify JavaScript and TypeScript examples and recipes without secrets or live service calls.
 *
 * Checks:
 * 1. Syntax check (`node --check`) on all .mjs/.js files.
 * 2. Native TypeScript parse/syntax + mocked runtime execution for all .ts examples
 *    with outbound network calls (fetch, http, https, net.Socket.connect) hard-blocked.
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
          const mcpUrl = input?.options?.mcpServers?.foragent?.url;
          globalThis.__FORAGENT_CAPTURED_URLS.push(String(mcpUrl));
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
          async generate() { return { text: 'mock-mastra-ok' }; }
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
            globalThis.__FORAGENT_CAPTURED_URLS.push(mcpUrl instanceof URL ? mcpUrl.href : String(mcpUrl));
          }
          async listTools() { return { foragent_doctor: {} }; }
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
          globalThis.__FORAGENT_CAPTURED_URLS.push(String(mcpUrl));
          return {
            async tools() { return { foragent_doctor: {} }; },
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
        export async function generateText() { return { text: 'mock-vercel-ai-sdk-ok' }; }
      \`,
    };
  }
  return nextLoad(url, context);
}
`;
}

function runMockedTsExample(root, rel) {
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

globalThis.__FORAGENT_CAPTURED_URLS = [];
module.register(pathToFileURL(${JSON.stringify(loaderPath)}).href);

await import(${JSON.stringify(targetUrl)});
// Give top-level async main() microtasks a tick to complete.
await new Promise((resolve) => setTimeout(resolve, 25));

assert.equal(realNetworkCalls, 0, 'Expected 0 real network calls');
assert.deepEqual(globalThis.__FORAGENT_CAPTURED_URLS, [${JSON.stringify(OFFICIAL_MCP_URL)}]);
`,
      'utf8',
    );

    execFileSync(process.execPath, [runnerPath], {
      env: {
        ...process.env,
        FORAGENT_ACCESS_TOKEN: 'test-token-no-network',
        FORAGENT_TARGET: '@29',
      },
      stdio: 'pipe',
    });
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
    runMockedTsExample(root, rel);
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
      writeFileSync(file, c.mutate(readFileSync(file, 'utf8')), 'utf8');
      let failed = false;
      try {
        runAll(repoCopy);
      } catch {
        failed = true;
      }
      assert.equal(failed, true, `Expected negative self-test ${c.name} to fail`);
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
