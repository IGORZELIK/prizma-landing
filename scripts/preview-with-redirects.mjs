#!/usr/bin/env node
// Local static preview that applies vercel.json redirects (astro preview does not).
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const dist = path.join(root, 'dist');
const vercel = JSON.parse(fs.readFileSync(path.join(root, 'vercel.json'), 'utf8'));
const port = Number(process.env.PORT || 4321);

const TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.xml': 'application/xml; charset=utf-8',
  '.txt': 'text/plain; charset=utf-8',
  '.md': 'text/markdown; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.webp': 'image/webp',
  '.woff2': 'font/woff2',
  '.mp4': 'video/mp4',
};

function normalize(pathname) {
  if (pathname.length > 1 && pathname.endsWith('/')) return pathname.slice(0, -1);
  return pathname || '/';
}

function findRedirect(pathname) {
  const candidates = [pathname, pathname === '/' ? null : `${pathname}/`].filter(Boolean);
  for (const source of candidates) {
    const rule = (vercel.redirects || []).find((r) => r.source === source);
    if (rule) return rule;
  }
  return null;
}

function resolveFile(pathname) {
  const clean = normalize(pathname);
  const tries = [
    path.join(dist, clean, 'index.html'),
    path.join(dist, `${clean}.html`),
    path.join(dist, clean),
  ];
  if (clean === '/') tries.unshift(path.join(dist, 'index.html'));
  for (const file of tries) {
    if (fs.existsSync(file) && fs.statSync(file).isFile()) return file;
  }
  return null;
}

const server = http.createServer((req, res) => {
  const url = new URL(req.url || '/', `http://${req.headers.host}`);
  const pathname = normalize(url.pathname);
  const redirect = findRedirect(pathname);
  if (redirect) {
    res.writeHead(redirect.statusCode || 301, { Location: redirect.destination });
    res.end();
    return;
  }
  const file = resolveFile(pathname);
  if (!file) {
    res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
    res.end('Not found');
    return;
  }
  const ext = path.extname(file);
  res.writeHead(200, { 'Content-Type': TYPES[ext] || 'application/octet-stream' });
  fs.createReadStream(file).pipe(res);
});

server.listen(port, '0.0.0.0', () => {
  console.log(`Preview with redirects on http://127.0.0.1:${port}`);
});
