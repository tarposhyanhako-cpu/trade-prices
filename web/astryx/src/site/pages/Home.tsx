import * as stylex from '@stylexjs/stylex';
import {MediaTheme} from '@astryxdesign/core/theme';
import {Section} from '@astryxdesign/core/Section';
import {VStack, HStack} from '@astryxdesign/core/Stack';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {Link} from '@astryxdesign/core/Link';
import {Button} from '@astryxdesign/core/Button';
import {List, ListItem} from '@astryxdesign/core/List';
import {Band, CONTENT_WIDTH, layout} from '../Frame';
import {P} from '../parts';
import type {Ctx} from '../ctx';

const FILE = 'Mount_Ararat_and_the_Yerevan_skyline_in_spring_%2850mm%29.jpg';

// The full-width photo behind the headline. Astryx has no hero or background-image component, so this is the one
// custom block on the page: the photo fills the band and a navy scrim (the theme's inverted colour) keeps the text readable.
const s = stylex.create({
  // Phones (below the theme's sm point, 640px) get a taller band so the peak shows above the text.
  hero: {position: 'relative', overflow: 'hidden', minHeight: {default: 560, '@media (not (min-width: 640px))': 640}, display: 'flex', flexDirection: 'column', justifyContent: 'flex-end'},
  photo: {position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover', objectPosition: {default: '50% 40%', '@media (not (min-width: 640px))': '60% 0%'}},
  scrim: {
    position: 'absolute', inset: 0,
    backgroundImage: {
      default: 'linear-gradient(90deg, color-mix(in srgb, var(--color-background-inverted) 88%, transparent) 0%, color-mix(in srgb, var(--color-background-inverted) 55%, transparent) 55%, transparent 100%)',
      '@media (not (min-width: 640px))': 'linear-gradient(0deg, color-mix(in srgb, var(--color-background-inverted) 94%, transparent) 0%, color-mix(in srgb, var(--color-background-inverted) 70%, transparent) 55%, transparent 85%)',
    },
  },
  front: {position: 'relative', width: '100%'},
});

export function Home({ctx, root}: {ctx: Ctx; root: string}) {
  return (
    <>
      <Section variant="transparent" padding={0} xstyle={s.hero}>
        <img
          {...stylex.props(s.photo)}
          src={ctx.photo.local ? `${root}${ctx.photo.w1920}` : ctx.photo.w1920}
          srcSet={ctx.photo.local ? `${root}${ctx.photo.w1920} 1920w, ${root}${ctx.photo.w3840} 3840w` : `${ctx.photo.w1920} 1920w, ${ctx.photo.w3840} 3840w`}
          sizes="100vw"
          fetchPriority="high"
          decoding="async"
          alt="Yerevan, with Mount Ararat behind it"
        />
        <VStack xstyle={s.scrim} aria-hidden="true" />
        <MediaTheme mode="dark">
          <Section variant="transparent" padding={0} paddingBlock={10} paddingInline={5} xstyle={s.front}>
              <VStack gap={8} maxWidth={CONTENT_WIDTH} xstyle={layout.centred}>
                <VStack gap={5} maxWidth={620}>
                  <Heading level={1} type="display-2" textWrap="balance">Research on Armenia's competitiveness and productivity</Heading>
                  <Text type="large" as="p">
                    {`${ctx.name} is an independent think tank. Our mission is to help Armenia raise its productivity and compete in world markets, through open, fact-based research and debate.`}
                  </Text>
                  <HStack gap={3} wrap="wrap">
                    <Button label={`About ${ctx.name}`} variant="primary" size="lg" href={`${root}about/`} />
                    <Button label={`Support ${ctx.short}`} variant="ghost" size="lg" href={`${root}support/`} />
                  </HStack>
                </VStack>
                <VStack maxWidth={620}>
                <Text type="supporting" as="p" color="primary">
                  Yerevan and Mount Ararat. Photo:{' '}
                  <Link href={`https://commons.wikimedia.org/wiki/File:${FILE}`} color="inherit" type="inherit" hasUnderline>Serouj Ourishian</Link>,{' '}
                  <Link href="https://creativecommons.org/licenses/by/4.0/" color="inherit" type="inherit" hasUnderline>CC BY 4.0</Link>, via Wikimedia Commons
                </Text>
                </VStack>
              </VStack>
          </Section>
        </MediaTheme>
      </Section>

      <Band>
        <VStack gap={4} maxWidth={720}>
          <Heading level={2}>Why it matters</Heading>
          <P>A country grows richer when its people and firms produce more with the time and resources they have. That is what productivity means. It is what allows wages to rise, firms to sell abroad, and families to plan for a better future.</P>
          <P>Armenia's economy has changed a great deal over the past three decades, but it is still hard to find clear answers to simple questions. How productive is Armenia? Where does it stand next to its neighbours? What would help its firms compete? These are the questions we work on.</P>
        </VStack>
      </Band>

      <Band isMuted>
        <VStack gap={4}>
          <Heading level={2}>What we do</Heading>
          <List hasDividers density="spacious" edge="flush">
            <ListItem
              href={`${root}reports/`}
              label={<Text type="large" weight="semibold">Research</Text>}
              description={<Text color="secondary">We study what drives productivity in Armenia and what holds it back, across the whole economy and industry by industry. The first reports are coming soon.</Text>}
            />
            <ListItem
              href={`${root}data/`}
              label={<Text type="large" weight="semibold">Data</Text>}
              description={<Text color="secondary">We build data that is missing today, starting with a long history of productivity in Armenia, and we share it freely.</Text>}
            />
            <ListItem
              href={`${root}events/`}
              label={<Text type="large" weight="semibold">Events</Text>}
              description={<Text color="secondary">We will bring together policymakers, firms and researchers to discuss how Armenia can become more productive and competitive. Dates will be announced on the Events page.</Text>}
            />
          </List>
        </VStack>
      </Band>

      <Band>
        <VStack gap={4} maxWidth={720} hAlign="start">
          <Heading level={2}>Support independent research</Heading>
          <P>Our work is free for everyone to read and use. Membership will open soon, for anyone who wants to support it.</P>
          <Button label={`Support ${ctx.short}`} variant="secondary" href={`${root}support/`} />
        </VStack>
      </Band>
    </>
  );
}
