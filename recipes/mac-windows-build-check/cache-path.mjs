import path from 'node:path';

export function defaultCacheDir(env = process.env) {
  return `${env.HOME}/.acme-cli/cache`;
}

export function moduleDir(metaUrl) {
  return new URL('.', metaUrl).pathname.replace(/\/$/, '');
}

export function cacheEntryPath(cacheDir, key) {
  const cleanKey = key.trim().replace(/^\/+/, '');
  return `${cacheDir}/${cleanKey}.json`;
}

export function isInsideCache(cacheDir, targetPath) {
  const rel = path.relative(cacheDir, targetPath);
  return rel !== '' && !rel.startsWith('..') && !rel.includes('/');
}
