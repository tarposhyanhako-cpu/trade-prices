import * as React from 'react';
import * as stylex from '@stylexjs/stylex';
import {Breadcrumbs, BreadcrumbItem} from '@astryxdesign/core/Breadcrumbs';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {VStack} from '@astryxdesign/core/Stack';
import {Grid} from '@astryxdesign/core/Grid';
import {List, ListItem} from '@astryxdesign/core/List';
import {Link} from '@astryxdesign/core/Link';
import {Band} from './Frame';

/** Top of every inner page: breadcrumb, title and one line of intro, on a plain grey band (as the Productivity Institute, Kiel and IFS do). */
export function PageHeader({root, title, intro}: {root: string; title: string; intro?: React.ReactNode}) {
  return (
    <Band isMuted padding={8}>
      <VStack gap={4} maxWidth={760}>
        <Breadcrumbs variant="supporting">
          <BreadcrumbItem href={root || './'}>Home</BreadcrumbItem>
          <BreadcrumbItem isCurrent>{title}</BreadcrumbItem>
        </Breadcrumbs>
        <Heading level={1}>{title}</Heading>
        {intro ? <Text type="large" as="p">{intro}</Text> : null}
      </VStack>
    </Band>
  );
}

/** Body copy: plain Text as a paragraph, per Astryx's layout guide. */
export function P({children}: {children: React.ReactNode}) {
  return <Text as="p">{children}</Text>;
}

// Responsive contract for article pages (About, Reports):
//   from the theme's lg point (1024px): "On this page" list in a 220px column beside the text, sticky while the text scrolls;
//   below it: one column, the list above the text.
// Custom because Astryx's Grid only reflows equal tracks, and a LayoutPanel can only move with useMediaQuery,
// which acts after the script runs; this is a static page, so the layout must be right at first paint.
const s = stylex.create({
  article: {
    display: 'grid',
    gridTemplateColumns: {default: 'minmax(0, 1fr)', '@media (min-width: 1024px)': '220px minmax(0, 1fr)'},
    columnGap: 'var(--spacing-10)',
    rowGap: 'var(--spacing-6)',
    alignItems: 'start',
  },
  toc: {position: {default: 'static', '@media (min-width: 1024px)': 'sticky'}, top: 'var(--spacing-6)'},
});

export function Article({toc, children}: {toc: {id: string; label: string}[]; children: React.ReactNode}) {
  return (
    <Grid xstyle={s.article}>
      <VStack gap={2} xstyle={s.toc} as="nav" aria-label="On this page">
        <Text type="label" weight="semibold" color="secondary">On this page</Text>
        <List density="compact" edge="flush">
          {toc.map(t => (
            <ListItem key={t.id} label={<Link href={`#${t.id}`}>{t.label}</Link>} />
          ))}
        </List>
      </VStack>
      <VStack gap={4} maxWidth={720}>{children}</VStack>
    </Grid>
  );
}

/** A heading that starts a part of an article and is the target of an "On this page" link. */
export function H2({id, children}: {id: string; children: React.ReactNode}) {
  return <Heading level={2} id={id}>{children}</Heading>;
}

/** A short paragraph that starts with a bold lead-in, as on the About and Reports pages. */
export function Lead({lead, children}: {lead: string; children: React.ReactNode}) {
  return <Text as="p"><Text weight="semibold">{lead}</Text> {children}</Text>;
}
