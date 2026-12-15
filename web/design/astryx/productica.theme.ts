import {defineTheme} from '@astryxdesign/core/theme';
// Productica theme for Astryx: the logo's navy and blue, cool slate neutrals (the "yearbook" redesign, Dec 2026).
export const colorModes = ['light'];
export default defineTheme({
  name: 'productica',
  color: { accent: ['#3346F5', '#8C9BFF'], neutralStyle: 'cool', contrast: 'standard' },
  typography: {
    scale: { base: 16, ratio: 1.25 },
    body: { family: 'Newsreader', fallbacks: 'Georgia, "Times New Roman", serif' },
    heading: { family: 'Hanken Grotesk', fallbacks: '"Noto Sans Armenian", system-ui, sans-serif', weight: '600' },
    code: { family: 'IBM Plex Mono', fallbacks: 'ui-monospace, Menlo, Consolas, monospace' },
  },
  radius: { base: 4, multiplier: 1 },
  motion: { tempo: 1, character: 'crisp' },
  tokens: {
    '--color-accent': '#3346F5',
    '--color-on-accent': '#FFFFFF',
    '--color-text-primary': '#14294A',
    '--color-text-secondary': '#4A5466',
    '--color-text-disabled': '#7D8696',
    '--color-background-body': '#EEF1F5',
    '--color-background-surface': '#FFFFFF',
    '--color-background-card': '#FFFFFF',
    '--color-background-muted': '#C9D0DA',
    '--color-background-inverted': '#14294A',
    '--color-border': '#14294A24',
    '--color-border-emphasized': '#14294A',
    '--color-border-control': '#5B6576',
  },
});
