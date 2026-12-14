// Runs at build time (node): writes the institute pages into site/ as static HTML made with Astryx components.
import * as React from 'react';
import {renderToString} from 'react-dom/server';
import {mkdirSync, writeFileSync} from 'node:fs';
import {dirname, join} from 'node:path';
import {App} from './site/App';
import {PAGES, rootOf, type Ctx} from './site/ctx';

const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

export function renderSite(ctx: Ctx, siteDir: string): string[] {
  const out: string[] = [];
  for (const page of PAGES) {
    const root = rootOf(page.path);
    const title = page.title === '{{full}}' ? ctx.full : `${page.title.replace('{{short}}', ctx.short)} | ${ctx.name}`;
    const body = renderToString(<App ctx={ctx} page={page} />);
    const data = JSON.stringify({ctx, id: page.id}).replace(/</g, '\\u003c');
    const a = `${root}assets/astryx/`;
    const html = `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="x-site-page" content="institute">
<title>${esc(title)}</title>
<meta name="description" content="${esc(page.description)}">
<link rel="icon" href="${root}assets/icon.svg" type="image/svg+xml">
<meta name="theme-color" content="#14294A">
<link rel="preload" href="${root}assets/fonts/source-sans-3-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="${root}assets/fonts/source-serif-4-latin-opsz-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="${a}site.css">
<script src="${a}client.js" defer></script>
</head>
<body>
<div id="app">${body}</div>
<script type="application/json" id="app-data">${data}</script>
</body>
</html>
`;
    const file = join(siteDir, page.path);
    mkdirSync(dirname(file), {recursive: true});
    writeFileSync(file, html);
    out.push(page.path);
  }
  return out;
}

