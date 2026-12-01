import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { cacheEntryPath, defaultCacheDir, isInsideCache, moduleDir } from './cache-path.mjs';

test('defaultCacheDir resolves under the current user home directory', () => {
  const dir = defaultCacheDir();
  assert.equal(path.isAbsolute(dir), true, `Expected an absolute path, got: ${dir}`);
  assert.equal(dir.startsWith(os.homedir()), true, `Expected path under ${os.homedir()}, got: ${dir}`);
});

test('moduleDir points to an existing local directory on this OS', () => {
  const dir = moduleDir(import.meta.url);
  assert.equal(fs.existsSync(dir), true, `Directory does not exist on this OS: ${dir}`);
});

test('isInsideCache accepts a direct entry and rejects traversal', () => {
  const base = path.join(os.tmpdir(), 'acme-cache-check');
  const entry = cacheEntryPath(base, 'tokens');
  assert.equal(path.dirname(entry), base);
  assert.equal(isInsideCache(base, path.join(base, 'nested', 'item.json')), false);
});
