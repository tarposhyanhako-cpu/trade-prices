// Productica's Astryx theme: the neutral theme with the institute's navy, its two typefaces and square-ish corners.
// Build with: npx astryx theme build src/themes/productica/producticaTheme.ts
import {defineTheme} from '@astryxdesign/core/theme';
import {themePalette} from '@astryxdesign/core/palette';
import {neutralTheme} from '@astryxdesign/theme-neutral/built';

export const colorModes = ['light'];

export const producticaTheme = defineTheme({
  name: 'productica',
  extends: neutralTheme,
  // Every colour role (tints, borders, icons, focus ring, secondary text) generated from two seeds:
  // the navy of the logo ring and a cool grey. Pinned recipe, so an upgrade keeps the same shades.
  palette: themePalette({accent: '#14294A', neutral: '#5B6573', recipe: 'astryx-oklch-v2'}),
  typography: {
    scale: {base: 17, ratio: 1.25},
    body: {family: 'Source Sans 3', fallbacks: '-apple-system, "Segoe UI", system-ui, sans-serif'},
    heading: {family: 'Source Serif 4', fallbacks: 'Georgia, "Times New Roman", serif', weight: 'semibold'},
  },
  radius: {base: 2, multiplier: 1},
  // Only the values that must stay exactly the brand's are fixed by hand.
  tokens: {
    '--color-accent': '#14294A',
    '--color-on-accent': '#FFFFFF',
    // Page and grey bands: the cool grey the live site uses; never cream.
    '--color-background-body': '#F2F4F6',
    '--color-background-surface': '#FFFFFF',
    '--color-background-muted': '#F2F4F6',
    // The footer band.
    '--color-background-inverted': '#14294A',
    // Intro paragraphs use the large type: bigger, not bolder (institute sites set intros in regular weight).
    '--text-large-weight': 'var(--font-weight-normal)',
    '--text-large-leading': '1.5',
  },
  // Phones (below the theme's sm point): the home headline steps down a size so "competitiveness" fits on one line.
  adaptations: {
    rules: [{when: {width: {below: 'sm'}}, value: {tokens: {'--text-display-2-size': 'var(--font-size-2xl)'}}},
    // The neutral base makes large text semibold on touch screens below 1024px; keep it normal weight (bigger, not bolder).
    {when: {pointer: 'coarse'}, value: {tokens: {'--text-large-weight': 'var(--font-weight-normal)', '--text-large-leading': '1.5'}}}],
  },
  // On the photo and the navy footer: white main button with navy text, white links, and a white focus ring.
  onDark: {
    tokens: {
      '--color-accent': '#FFFFFF',
      '--color-on-accent': '#14294A',
      '--color-text-accent': '#FFFFFF',
      '--focus-outline-color': '#FFFFFF',
    },
    // The second button on the photo keeps a visible edge, so it reads as a button and not as loose text.
    components: {button: {'variant:ghost': {borderWidth: 'var(--border-width)', borderStyle: 'solid', borderColor: 'currentColor'}}},
  },
});
