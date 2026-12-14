import * as stylex from '@stylexjs/stylex';
import {VStack, HStack} from '@astryxdesign/core/Stack';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {Link} from '@astryxdesign/core/Link';
import {Button} from '@astryxdesign/core/Button';
import {List, ListItem} from '@astryxdesign/core/List';
import {Table, pixel, proportional} from '@astryxdesign/core/Table';
import {EmptyState} from '@astryxdesign/core/EmptyState';
import {Band} from '../Frame';
import {PageHeader, P, Article, H2, Lead} from '../parts';
import {type Ctx, type DataRow, toolUrl} from '../ctx';

type Props = {ctx: Ctx; root: string};
const GITHUB = 'https://github.com/tarposhyanhako-cpu/trade-prices';

export function Tools({ctx, root}: Props) {
  return (
    <>
      <PageHeader root={root} title="Tools" intro="Interactive data on Armenia's economy." />
      <Band>
        <List hasDividers density="spacious" edge="flush">
          {ctx.tools.map(t => (
            <ListItem
              key={t.href}
              href={toolUrl(root, t)}
              align="start"
              label={<Heading level={2}>{t.label}</Heading>}
              description={
                <VStack gap={1}>
                  <Text>{t.text}</Text>
                  {t.updated ? <Text type="supporting" color="secondary">{t.updated}</Text> : null}
                </VStack>
              }
            />
          ))}
        </List>
      </Band>
    </>
  );
}

export function Reports({ctx, root}: Props) {
  return (
    <>
      <PageHeader root={root} title="Reports" intro="Research on Armenia's productivity and competitiveness. The first reports are coming soon." />
      <Band>
        <Article toc={[{id: 'published', label: 'Published'}, {id: 'series', label: 'Report series'}]}>
          <H2 id="published">Published</H2>
          <Text as="p" color="secondary">No reports have been published yet.</Text>
          <H2 id="series">Report series</H2>
          <Lead lead="Armenia's productivity.">
            How productive Armenia's economy is, how this has changed over time, and how it compares with its neighbours and with other markets. Based on our <Link href={`${root}data/`} hasUnderline>productivity data</Link>.
          </Lead>
          <Lead lead="Industry studies.">
            Each study takes one industry, for example brandy, and follows its supply chain through Armenia's economy: what it buys from other industries, what it imports and what it adds to the economy.
          </Lead>
        </Article>
      </Band>
    </>
  );
}

// Responsive contract (Table docs, "Phone-first page"): from the theme's lg point (1024px) the datasets are a Table;
// (the four column floors need about 800px, so md would scroll); below it the same rows are a List with dividers. Both are rendered; a StyleX display rule picks one at first paint.
const dt = stylex.create({
  wide: {display: {default: 'none', '@media (min-width: 1024px)': 'block'}},
  narrow: {display: {default: 'block', '@media (min-width: 1024px)': 'none'}},
});

function Downloads({row}: {row: DataRow}) {
  if (!row.downloads.length) return null;
  return (
    <HStack gap={2} wrap="wrap">
      <Text>Download:</Text>
      {row.downloads.map(d => <Link key={d.href} href={d.href} hasUnderline>{d.label}</Link>)}
    </HStack>
  );
}

function DataTable({rows}: {rows: DataRow[]}) {
  const empty = <EmptyState title="The datasets will be listed here soon." isCompact />;
  return (
    <>
      <VStack xstyle={dt.wide}>
        <Table
          data={rows}
          idKey="href"
          verticalAlign="top"
          emptyState={empty}
          columns={[
            {key: 'name', header: 'Dataset', width: pixel(160), renderCell: (r: DataRow) => <Link href={r.href} hasUnderline weight="semibold">{r.name}</Link>},
            {key: 'covers', header: 'What it covers', width: proportional(2, {minWidth: 280}),
             renderCell: (r: DataRow) => <VStack gap={1}><Text>{r.covers}</Text><Downloads row={r} /></VStack>},
            {key: 'source', header: 'Source', width: proportional(1, {minWidth: 200})},
            {key: 'latest', header: 'Latest data', width: pixel(140)},
          ]}
        />
      </VStack>
      <VStack xstyle={dt.narrow}>
        {rows.length ? (
          <List hasDividers edge="flush" density="spacious">
            {rows.map(r => (
              <ListItem
                key={r.href}
                align="start"
                label={<Link href={r.href} hasUnderline weight="semibold">{r.name}</Link>}
                description={
                  <VStack gap={2}>
                    <Text>{r.covers}</Text>
                    <Downloads row={r} />
                    <Text type="supporting" color="secondary">{`Source: ${r.source}`}</Text>
                    <Text type="supporting" color="secondary">{`Latest data: ${r.latest}`}</Text>
                  </VStack>
                }
              />
            ))}
          </List>
        ) : empty}
      </VStack>
    </>
  );
}

export function Data({ctx, root}: Props) {
  // The intro names the first year of the data, so it shows only when the productivity data was built in this run.
  const intro = ctx.prod
    ? `A long-run productivity dataset for Armenia. Figures from ${ctx.prod.first} are available now, and we are extending the series back to 1960.`
    : undefined;
  return (
    <>
      <PageHeader root={root} title="Data" intro={intro} />
      <Band>
        <VStack gap={4}>
          <Heading level={2}>Available now</Heading>
          <DataTable rows={ctx.dataRows} />
        </VStack>
      </Band>
      <Band isMuted>
        <VStack gap={4} maxWidth={720}>
          <Heading level={2}>Being built: productivity since 1960</Heading>
          <Text type="large" as="p">Productivity figures for Armenia before 1990 are not available today. We are rebuilding them.</Text>
          <List listStyle="disc" density="compact">
            <ListItem label={<Text>For 1960 to 1990 we use the statistical yearbooks of the Armenian SSR.</Text>} />
            <ListItem label={<Text>From 1990 we link them to Armstat data.</Text>} />
            <ListItem label={<Text>The series will cover labour productivity, total factor productivity and GDP per person, published as one series with a source note for each period.</Text>} />
          </List>
        </VStack>
      </Band>
      <Band>
        <VStack gap={4} maxWidth={720}>
          <Heading level={2}>How the data is checked</Heading>
          <List listStyle="disc" density="compact">
            <ListItem label={<Text>Every update runs automatic quality checks before it is published. If a check fails, the published page stays as it was.</Text>} />
            <ListItem label={<Text>The code and data are public on <Link href={GITHUB} hasUnderline>GitHub</Link>.</Text>} />
          </List>
        </VStack>
      </Band>
    </>
  );
}

export function Events({root}: Props) {
  return (
    <>
      <PageHeader root={root} title="Events" intro="Discussions on productivity and competitiveness with policymakers, firms and researchers. Dates will be announced on this page." />
      <Band>
        <EmptyState title="No events are scheduled yet." headingLevel={2} />
      </Band>
    </>
  );
}

export function About({ctx, root}: Props) {
  const p = ctx.prod;
  return (
    <>
      <PageHeader
        root={root}
        title={`About ${ctx.name}`}
        intro={`${ctx.name}, the Institute for Competitiveness and Productivity, is an independent think tank on Armenia's economy. Our mission is to help Armenia raise its productivity and compete in world markets, through open, fact-based research, data and debate.`}
      />
      <Band>
        <Article
          toc={[
            {id: 'terms', label: 'Competitiveness and productivity'},
            {id: 'work', label: 'Our work'},
            {id: 'principles', label: 'How we work'},
            {id: 'funding', label: 'Funding'},
            {id: 'people', label: 'People'},
            {id: 'contact', label: 'Contact'},
          ]}>
          <H2 id="terms">Competitiveness and productivity</H2>
          <Lead lead="Productivity">measures how well an economy turns work and capital into goods and services. The simplest measure is the value produced in one hour of work. Over the long run, productivity decides how fast wages and living standards can rise.</Lead>
          <Lead lead="Competitiveness">is the ability of Armenian firms to succeed in world markets while raising living standards at home. It depends on productivity, on prices and costs, and on the policies and institutions that firms work under.</Lead>
          {p ? <P>{`In ${p.y0} an hour of work in Armenia produced ${p.v0}% of what it produced in the United States, adjusted for prices. By ${p.y1} the figure was ${p.v1}%.`}</P> : null}

          <H2 id="work">Our work</H2>
          <List listStyle="disc" density="compact">
            <ListItem label={<Text><Link href={`${root}reports/`} hasUnderline>Research</Link>: reports on Armenia's productivity and competitiveness, including studies of single industries and their supply chains.</Text>} />
            <ListItem label={<Text><Link href={`${root}data/`} hasUnderline>Data</Link>: a long-run productivity dataset for Armenia, which we are extending back to 1960.</Text>} />
            <ListItem label={<Text><Link href={`${root}tools/`} hasUnderline>Tools</Link>: free tools on productivity, trade prices, city prices and exchange rates that support our research.</Text>} />
            <ListItem label={<Text><Link href={`${root}events/`} hasUnderline>Events</Link>: discussions on productivity and competitiveness with policymakers, firms and researchers.</Text>} />
          </List>

          <H2 id="principles">How we work</H2>
          <Lead lead="Independence.">We decide our own research agenda and reach our own conclusions.</Lead>
          <Lead lead="Openness.">Our data, methods and code are public on <Link href={GITHUB} hasUnderline>GitHub</Link>, so anyone can check and reuse them. Our tools and data are free to use.</Lead>
          <Lead lead="Evidence.">We name the source of every number. Every data update runs automatic quality checks before it is published, and if a check fails the published page stays as it was.</Lead>

          <H2 id="funding">Funding</H2>
          <P>Membership for $3 a month will open soon, for anyone who wants to support our work. See <Link href={`${root}support/`} hasUnderline>{`Support ${ctx.short}`}</Link>.</P>

          <H2 id="people">People</H2>
          <Text as="p" color="secondary">The team will be listed here soon.</Text>

          <H2 id="contact">Contact</H2>
          <Text as="p" color="secondary">Contact details will be added soon.</Text>
        </Article>
      </Band>
    </>
  );
}

export function Support({ctx, root}: Props) {
  return (
    <>
      <PageHeader root={root} title={`Support ${ctx.short}`} intro="Members support independent research on Armenia's competitiveness and productivity for $3 a month. Membership will open soon." />
      <Band>
        <VStack gap={5} maxWidth={720} hAlign="start">
          <Text type="large" as="p">Our research, data and tools are free to read and use, whether or not you are a member.</Text>
          <Button label="Membership opens soon" variant="primary" size="lg" isDisabled />
        </VStack>
      </Band>
    </>
  );
}
