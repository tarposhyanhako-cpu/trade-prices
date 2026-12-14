// Builds the Astryx institute pages.
//   node web/astryx/build.mjs                      bundle only (into web/astryx/dist)
//   node web/astryx/build.mjs <ctx.json> <site>    bundle, then write the pages and their assets into <site>
// web/build.py runs the second form at its end, with the facts it computed from the checked data.
import * as esbuild from 'esbuild';
import stylex from '@stylexjs/unplugin/esbuild';
import {copyFileSync, mkdirSync, readFileSync, rmSync} from 'node:fs';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const dist = join(here, 'dist');
// classNamePrefix: the site's own StyleX classes must never share a name with Core's prebuilt ones (an unlayered
// site rule would override Core's layered rule of the same name; that hid the Tools mega menu).
// Each bundle gets its own empty folder: the StyleX plugin writes its CSS into the first .css file it finds next to the bundle.
rmSync(dist, {recursive: true, force: true});
for (const d of ['render', 'client']) mkdirSync(join(dist, d), {recursive: true});
const sx = () => stylex({dev: false, runtimeInjection: false, useCSSLayers: false, classNamePrefix: 'pr', unstable_moduleResolution: {type: 'commonJS'}});
const common = {absWorkingDir: here, bundle: true, jsx: 'automatic', loader: {'.css': 'empty'}, logLevel: 'warning', legalComments: 'none'};

// 1. The page renderer (node). Its StyleX rules are written to dist/render/stylex.css.
await esbuild.build({...common, entryPoints: ['src/render.tsx'], platform: 'node', format: 'esm', outfile: join(dist, 'render', 'render.mjs'), packages: 'external', plugins: [sx()]});
// 2. The browser script that hydrates the pages (same components, so the same StyleX classes).
await esbuild.build({...common, entryPoints: ['src/client.tsx'], platform: 'browser', format: 'iife', minify: true, outfile: join(dist, 'client', 'client.js'),
  define: {'process.env.NODE_ENV': '"production"'}, plugins: [sx()]});
// 3. One stylesheet (src/site.css): Astryx reset + components, the built Productica theme and fonts, then the site's own StyleX rules.
await esbuild.build({absWorkingDir: here, entryPoints: ['src/site.css'], bundle: true, minify: true, outfile: join(dist, 'site.css'),
  external: ['*.woff2'], logLevel: 'warning'});

const [ctxPath, siteDir] = process.argv.slice(2);
if (ctxPath && siteDir) {
  const site = resolve(siteDir);
  const {renderSite} = await import(pathToFileURL(join(dist, 'render', 'render.mjs')).href);
  const pages = renderSite(JSON.parse(readFileSync(ctxPath, 'utf8')), site);
  mkdirSync(join(site, 'assets', 'astryx'), {recursive: true});
  copyFileSync(join(dist, 'client', 'client.js'), join(site, 'assets', 'astryx', 'client.js'));
  copyFileSync(join(dist, 'site.css'), join(site, 'assets', 'astryx', 'site.css'));
  console.log(`web/astryx: ${pages.length} institute pages written with Astryx (${pages.join(', ')}).`);
}
