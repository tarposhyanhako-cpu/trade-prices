// Runs in the browser: takes over the HTML that was rendered at build time, so the Tools menu and the phone menu work.
import * as React from 'react';
import {hydrateRoot} from 'react-dom/client';
import {App} from './site/App';
import {PAGES, type Ctx} from './site/ctx';

const el = document.getElementById('app');
const data = document.getElementById('app-data');
if (el && data) {
  const {ctx, id} = JSON.parse(data.textContent || '{}') as {ctx: Ctx; id: string};
  const page = PAGES.find(p => p.id === id);
  if (page) hydrateRoot(el, <App ctx={ctx} page={page} />);
}
