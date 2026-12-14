// Productica's Astryx theme: the neutral theme with the institute's navy, its two typefaces and square-ish corners.
// Build with: npx astryx theme build src/themes/productica/producticaTheme.ts
import {defineTheme} from '@astryxdesign/core/theme';
import {neutralTheme} from '@astryxdesign/theme-neutral/built';

export const colorModes = ['light'];

export const producticaTheme = defineTheme({
  name: 'productica',
  extends: neutralTheme,
  typography: {
    scale: {base: 17, ratio: 1.25},
    body: {family: 'Source Sans 3', fallbacks: '-apple-system, "Segoe UI", system-ui, sans-serif'},
    heading: {family: 'Source Serif 4', fallbacks: 'Georgia, "Times New Roman", serif', weight: 'semibold'},
  },
  radius: {base: 2, multiplier: 1},
  tokens: {
    // Navy from the logo ring: links, the main button, focus ring.
    '--color-accent': '#14294A',
    '--color-on-accent': '#FFFFFF',
    '--color-text-accent': '#1F3F73',
    // Cool grey page and bands; never cream.
    '--color-background-body': '#F2F4F6',
    '--color-background-surface': '#FFFFFF',
    '--color-background-muted': '#F2F4F6',
    // The footer band.
    '--color-background-inverted': '#14294A',
    '--focus-outline-color': 'var(--color-accent)',
    // Intro paragraphs use the large type: bigger, not bolder (institute sites set intros in regular weight).
    '--text-large-weight': 'var(--font-weight-normal)',
    '--text-large-leading': '1.5',
  },
  // Phones: the home headline steps down a size so long words such as "competitiveness" fit on one line.
  adaptations: {
    rules: [{when: {width: {below: 'sm'}}, value: {tokens: {'--text-display-2-size': 'var(--font-size-2xl)'}}}],
  },
  // On the photo and the navy footer: white main button with navy text, white links.
  onDark: {
    tokens: {'--color-accent': '#FFFFFF', '--color-on-accent': '#14294A', '--color-text-accent': '#FFFFFF'},
    // The second button on the photo keeps a visible edge, so it reads as a button and not as loose text.
    components: {button: {'variant:ghost': {borderWidth: '1px', borderStyle: 'solid', borderColor: 'currentColor'}}},
  },
});
