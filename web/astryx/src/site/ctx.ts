// The facts web/build.py has already computed from the checked data, passed to the Astryx pages as JSON.
// Nothing here is typed by hand: every value comes from web/config.json or the data in the repository.
export type Tool = {label: string; href: string; text: string; updated: string};
export type NavItem = {label: string; href: string; menu?: string};
export type Prod = {first: number; last: number; countries: number; y0: number; v0: number; y1: number; v1: number};
export type DataRow = {href: string; name: string; covers: string; source: string; latest: string; downloads: {label: string; href: string}[]};
/** The home photo: copied into site/assets/photos/ by web/build.py when it can download it, else the Wikimedia address. */
export type Photo = {local: boolean; w1920: string; w3840: string};
export type Ctx = {
  name: string;
  descriptor: string;
  full: string;
  short: string;
  year: number;
  nav: NavItem[];
  tools: Tool[];
  prod: Prod | null;
  dataRows: DataRow[];
  photo: Photo;
};
export type PageId = 'home' | 'tools' | 'reports' | 'data' | 'events' | 'about' | 'support';
export type PageInfo = {id: PageId; path: string; here: string; title: string; description: string};

export const PAGES: PageInfo[] = [
  {id: 'home', path: 'index.html', here: '', title: '{{full}}',
   description: 'Productica, Institute for Competitiveness and Productivity, is an independent think tank on Armenia\'s competitiveness and productivity.'},
  {id: 'tools', path: 'tools/index.html', here: 'tools/', title: 'Tools', description: 'Interactive data tools on Armenia\'s trade, productivity and prices.'},
  {id: 'reports', path: 'reports/index.html', here: 'reports/', title: 'Reports',
   description: 'Research reports of Productica, Institute for Competitiveness and Productivity, on Armenia\'s productivity and competitiveness. The first reports are coming soon.'},
  {id: 'data', path: 'data/index.html', here: 'data/', title: 'Data',
   description: 'Long-run productivity data for Armenia from Productica, Institute for Competitiveness and Productivity: what is available now and what is being built.'},
  {id: 'events', path: 'events/index.html', here: 'events/', title: 'Events',
   description: 'Events of Productica, Institute for Competitiveness and Productivity. Dates will be announced here.'},
  {id: 'about', path: 'about/index.html', here: 'about/', title: 'About',
   description: 'About Productica, Institute for Competitiveness and Productivity: our mission, what we mean by competitiveness and productivity, how we work and how we are funded.'},
  {id: 'support', path: 'support/index.html', here: 'support/', title: 'Support {{short}}',
   description: 'Become a member of Productica, Institute for Competitiveness and Productivity, for $3 a month. Membership will open soon.'},
];

/** Relative path from a page back to the site root ("" for the home page, "../" one level down). */
export function rootOf(path: string): string {
  return '../'.repeat(path.split('/').length - 1);
}
export function toolUrl(root: string, t: Tool): string {
  return `${root}${t.href}?lang=en`;
}
