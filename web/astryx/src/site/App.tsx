import * as React from 'react';
import {Frame} from './Frame';
import {Home} from './pages/Home';
import {Tools, Reports, Data, Events, About, Support} from './pages/Inner';
import {type Ctx, type PageInfo, rootOf} from './ctx';

const BODY = {home: Home, tools: Tools, reports: Reports, data: Data, events: Events, about: About, support: Support};

export function App({ctx, page}: {ctx: Ctx; page: PageInfo}) {
  const root = rootOf(page.path);
  const Body = BODY[page.id];
  return (
    <Frame ctx={ctx} page={page} root={root}>
      <Body ctx={ctx} root={root} />
    </Frame>
  );
}
