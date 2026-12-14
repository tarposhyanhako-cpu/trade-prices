import * as React from 'react';
import * as stylex from '@stylexjs/stylex';
import {Theme} from '@astryxdesign/core/theme';
import {MediaTheme} from '@astryxdesign/core/theme';
import {AppShell} from '@astryxdesign/core/AppShell';
import {TopNav, TopNavHeading, TopNavItem, TopNavMegaMenu, TopNavMegaMenuItem, useTopNavRenderMode} from '@astryxdesign/core/TopNav';
import {Button} from '@astryxdesign/core/Button';
import {Section} from '@astryxdesign/core/Section';
import {Grid} from '@astryxdesign/core/Grid';
import {VStack, StackItem} from '@astryxdesign/core/Stack';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {Link} from '@astryxdesign/core/Link';
import {List, ListItem} from '@astryxdesign/core/List';
import {Divider} from '@astryxdesign/core/Divider';
import {themes, defaultThemeSlug, themeModes} from '../astryx-themes.js';
import {type Ctx, type PageInfo, toolUrl} from './ctx';

// Custom StyleX, each with a reason: Astryx has no component for these.
const s = stylex.create({
  // The logo file: Astryx has no image component for a brand mark, so a plain img at the nav's icon size.
  logo: {width: 'var(--size-element-md)', height: 'var(--size-element-md)', display: 'block'},
  // One content line for the whole site, centred: Section's own documented pattern (maxWidth + auto margins).
  centred: {marginInline: 'auto', width: '100%'},
  // The footer band takes the theme's inverted surface (navy).
  footer: {backgroundColor: 'var(--color-background-inverted)'},
  megaItems: {gridColumn: '1 / -1'},
  // The bar's items sit on the same content line as the page below.
  bar: {maxWidth: 1120, marginInline: 'auto', width: '100%'},
});

export const CONTENT_WIDTH = 1120;

/** One full-width band of the page with the content centred on the site's content line. */
export function Band({children, isMuted = false, padding = 10, label}: {children: React.ReactNode; isMuted?: boolean; padding?: 0 | 6 | 8 | 10; label?: string}) {
  return (
    <Section variant={isMuted ? 'muted' : 'transparent'} padding={0} paddingBlock={padding} paddingInline={5} aria-label={label}>
      <VStack maxWidth={CONTENT_WIDTH} xstyle={s.centred}>
        {children}
      </VStack>
    </Section>
  );
}

// On the phone bar there is room for the name but not the long descriptor, and the Support button takes the small size.
function Brand({ctx, root}: {ctx: Ctx; root: string}) {
  const isPhone = useTopNavRenderMode() === 'mobile-bar';
  return (
    <TopNavHeading
      heading={ctx.name}
      subheading={isPhone ? undefined : ctx.descriptor}
      headingHref={root || './'}
      logo={<img src={`${root}assets/icon.svg`} alt="" {...stylex.props(s.logo)} />}
    />
  );
}

function SupportAction({ctx, root}: {ctx: Ctx; root: string}) {
  const isPhone = useTopNavRenderMode() === 'mobile-bar';
  return <Button label={`Support ${ctx.short}`} variant="primary" size={isPhone ? 'sm' : 'md'} href={`${root}support/`} />;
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
        </>
      }
      endContent={<SupportAction ctx={ctx} root={root} />}
    />
  );
}

function FooterHeading({children}: {children: string}) {
  return <Text as="h2" type="label" weight="semibold">{children}</Text>;
}

function Footer({ctx, root}: {ctx: Ctx; root: string}) {
  const institute = ctx.nav.filter(n => n.menu !== 'tools');
  return (
    <MediaTheme mode="dark">
      <Section variant="transparent" padding={0} paddingBlock={8} paddingInline={5} xstyle={s.footer} aria-label="Site footer">
        <VStack gap={6} maxWidth={CONTENT_WIDTH} xstyle={s.centred}>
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
  );
}

export function Frame({ctx, page, root, children}: {ctx: Ctx; page: PageInfo; root: string; children: React.ReactNode}) {
  return (
    <Theme theme={themes[defaultThemeSlug]} mode={themeModes[defaultThemeSlug] ?? 'system'}>
      <AppShell height="auto" variant="section" contentPadding={0} topNav={<Header ctx={ctx} page={page} root={root} />}>
        {/* Short pages (Events, Tools) still end with the footer at the bottom of the window. */}
        <VStack minHeight="100dvh">
          <StackItem size="fill">{children}</StackItem>
          <Footer ctx={ctx} root={root} />
        </VStack>
      </AppShell>
    </Theme>
  );
}
