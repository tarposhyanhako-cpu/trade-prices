import * as React from 'react';
import * as stylex from '@stylexjs/stylex';
import {Theme, MediaTheme} from '@astryxdesign/core/theme';
import {AppShell} from '@astryxdesign/core/AppShell';
import {TopNav, TopNavHeading, TopNavItem, TopNavMegaMenu, TopNavMegaMenuItem, useTopNavRenderMode} from '@astryxdesign/core/TopNav';
import {Button} from '@astryxdesign/core/Button';
import {Section} from '@astryxdesign/core/Section';
import {Grid} from '@astryxdesign/core/Grid';
import {HStack, VStack} from '@astryxdesign/core/Stack';
import {Text} from '@astryxdesign/core/Text';
import {Link} from '@astryxdesign/core/Link';
import {List, ListItem} from '@astryxdesign/core/List';
import {Divider} from '@astryxdesign/core/Divider';
import {themes, defaultThemeSlug, themeModes} from '../astryx-themes.js';
import {type Ctx, type PageInfo, toolUrl} from './ctx';

export const CONTENT_WIDTH = 1120;

// Custom StyleX, each with a reason: no Astryx prop or component covers these.
export const layout = stylex.create({
  // Section's documented centring pattern: maxWidth plus auto inline margins (long-hand; the shorthand loses).
  centred: {marginInlineStart: 'auto', marginInlineEnd: 'auto', width: '100%'},
});
const s = stylex.create({
  // The logo file at the nav's control height. Astryx has no image component for a brand mark.
  logo: {width: 'var(--size-element-md)', height: 'var(--size-element-md)', display: 'block'},
  // The footer band takes the theme's inverted surface (navy).
  footer: {backgroundColor: 'var(--color-background-inverted)'},
  // AppShell keeps min-height 100dvh even with height auto; the footer sits outside it, so short pages would show a white gap.
  shell: {minHeight: 'auto'},
  // The mega panel lays its children on a 2-column grid; the tool list spans both so it gets two columns of its own.
  megaItems: {gridColumn: '1 / -1'},
  // Width switches for the bar, picked by CSS at first paint (lg is the theme's 1024px point).
  fromLg: {display: {default: 'none', '@media (min-width: 1024px)': 'flex'}},
  belowLg: {display: {default: 'flex', '@media (min-width: 1024px)': 'none'}},
  fromSm: {display: {default: 'none', '@media (min-width: 640px)': 'flex'}},
  // The bar's items sit on the page's content line: the content width plus the bar's own inline padding on each side.
  // Its inline padding matches the Band's (spacing-5), so brand and button line up with the page text.
  bar: {paddingInlineStart: 'var(--spacing-5)', paddingInlineEnd: 'var(--spacing-5)', maxWidth: `calc(${CONTENT_WIDTH}px + 2 * var(--spacing-5))`, marginInlineStart: 'auto', marginInlineEnd: 'auto', width: '100%'},
});

/** One full-width band of the page, with its content centred on the site's content line. */
export function Band({children, isMuted = false, padding = 10}: {children: React.ReactNode; isMuted?: boolean; padding?: 0 | 6 | 8 | 10}) {
  return (
    <Section variant={isMuted ? 'muted' : 'transparent'} padding={0} paddingBlock={padding} paddingInline={5}>
      <VStack maxWidth={CONTENT_WIDTH} xstyle={layout.centred}>
        {children}
      </VStack>
    </Section>
  );
}

// The descriptor needs the theme's lg width (1024px): below it the bar would wrap. Both headings are rendered and a CSS
// display rule picks one, so the server-rendered bar is already right at first paint (no jump on hydration).
// The phone bar and the drawer (render mode other than 'default') show the name only.
function Brand({ctx, root}: {ctx: Ctx; root: string}) {
  const isFull = useTopNavRenderMode() === 'default';
  const logo = <img src={`${root}assets/icon.svg`} alt="" {...stylex.props(s.logo)} />;
  const short = <TopNavHeading heading={ctx.name} headingHref={root || './'} logo={logo} />;
  if (!isFull) return short;
  return (
    <>
      <HStack xstyle={s.fromLg}><TopNavHeading heading={ctx.name} subheading={ctx.descriptor} headingHref={root || './'} logo={logo} /></HStack>
      <HStack xstyle={s.belowLg}>{short}</HStack>
    </>
  );
}

// On phones (below the theme's sm point, 640px) the name and the button do not both fit, so a CSS rule leaves the
// button out of the bar; there Support Productica is the last item of the menu drawer (DrawerSupport).
function SupportAction({ctx, root}: {ctx: Ctx; root: string}) {
  const isFull = useTopNavRenderMode() === 'default';
  return (
    <HStack xstyle={s.fromSm}>
      <Button label={`Support ${ctx.short}`} variant="primary" size={isFull ? 'md' : 'sm'} href={`${root}support/`} />
    </HStack>
  );
}

function DrawerSupport({ctx, page, root}: {ctx: Ctx; page: PageInfo; root: string}) {
  if (useTopNavRenderMode() !== 'drawer') return null;
  return <TopNavItem label={`Support ${ctx.short}`} href={`${root}support/`} isSelected={page.here === 'support/'} />;
}

function Header({ctx, page, root}: {ctx: Ctx; page: PageInfo; root: string}) {
  return (
    <TopNav
      label="Main"
      xstyle={s.bar}
      heading={<Brand ctx={ctx} root={root} />}
      startContent={
        <>
          {ctx.nav.map(n =>
            n.menu === 'tools' ? (
              // TopNavMegaMenu has no selected state; on /tools/ the breadcrumb shows where the reader is.
              <TopNavMegaMenu
                key={n.href}
                label={n.label}
                items={
                  <Grid columns={{minWidth: 240, max: 2}} gap={2} xstyle={s.megaItems}>
                    {ctx.tools.map(t => (
                      <TopNavMegaMenuItem key={t.href} title={t.label} description={t.text} href={toolUrl(root, t)} />
                    ))}
                    <TopNavMegaMenuItem title="All tools" description="Interactive data on Armenia's economy." href={`${root}${n.href}`} />
                  </Grid>
                }
              />
            ) : (
              <TopNavItem key={n.href} label={n.label} href={`${root}${n.href}`} isSelected={page.here === n.href} />
            ),
          )}
          <DrawerSupport ctx={ctx} page={page} root={root} />
        </>
      }
      endContent={<SupportAction ctx={ctx} root={root} />}
    />
  );
}

function FooterHeading({children}: {children: string}) {
  return <Text as="h2" type="label" weight="semibold">{children}</Text>;
}

// The site footer. Astryx has no page-footer component (LayoutFooter is a pinned panel footer), so the native
// footer element gives the contentinfo landmark; everything inside it is Astryx.
function Footer({ctx, root}: {ctx: Ctx; root: string}) {
  const institute = ctx.nav.filter(n => n.menu !== 'tools');
  return (
    <footer>
      <MediaTheme mode="dark">
        <Section variant="transparent" padding={0} paddingBlock={8} paddingInline={5} xstyle={s.footer}>
          <VStack gap={6} maxWidth={CONTENT_WIDTH} xstyle={layout.centred}>
            <Grid columns={{minWidth: 200, max: 4}} gap={6}>
              <VStack gap={1}>
                <Text type="large" weight="semibold">{ctx.name}</Text>
                <Text type="supporting" color="secondary">{ctx.descriptor}</Text>
              </VStack>
              <List density="compact" edge="flush" header={<FooterHeading>Tools</FooterHeading>}>
                {ctx.tools.map(t => (
                  <ListItem key={t.href} label={<Link href={toolUrl(root, t)} color="inherit">{t.label}</Link>} />
                ))}
              </List>
              <List density="compact" edge="flush" header={<FooterHeading>Institute</FooterHeading>}>
                {institute.map(n => (
                  <ListItem key={n.href} label={<Link href={`${root}${n.href}`} color="inherit">{n.label}</Link>} />
                ))}
                <ListItem label={<Link href={`${root}support/`} color="inherit">{`Support ${ctx.short}`}</Link>} />
              </List>
              <VStack gap={2}>
                <FooterHeading>Code and data</FooterHeading>
                <Text color="secondary">The code and data behind the tools are public.</Text>
                <Link href="https://github.com/tarposhyanhako-cpu/trade-prices" hasUnderline color="inherit">Code and data on GitHub</Link>
              </VStack>
            </Grid>
            <Divider />
            <Text type="supporting" color="secondary">{`© ${ctx.year} ${ctx.full}`}</Text>
          </VStack>
        </Section>
      </MediaTheme>
    </footer>
  );
}

export function Frame({ctx, page, root, children}: {ctx: Ctx; page: PageInfo; root: string; children: React.ReactNode}) {
  return (
    <Theme theme={themes[defaultThemeSlug]} mode={(themeModes as Record<string, 'light' | 'dark' | 'system'>)[defaultThemeSlug] ?? 'system'}>
      <AppShell xstyle={s.shell} height="auto" variant="section" contentPadding={0} topNav={<Header ctx={ctx} page={page} root={root} />}>
        {children}
      </AppShell>
      <Footer ctx={ctx} root={root} />
    </Theme>
  );
}
