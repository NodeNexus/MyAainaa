// The recommender of Vastra in JavaScript. build-apps.mjs checks that it answers like recommend.py.
import { ITEMS, OCCASIONS } from './catalogue.js';

/** Python rounds halves to the even number. */
const round = (value) => { const low = Math.floor(value), rest = value - low; return rest > 0.5 || (rest === 0.5 && low % 2) ? low + 1 : low; };

const SORTS = {
  match: (a, b) => b.score - a.score || a.price - b.price,
  price: (a, b) => a.price - b.price,
  rating: (a, b) => b.rating - a.rating || a.price - b.price,
  delivery: (a, b) => a.days - b.days || a.price - b.price,
};

export function recommend({ wearer, occasion, budget, colours = [], garments = [], sort = 'match' }) {
  const found = [];
  for (const item of ITEMS) {
    if (item.for !== wearer || !OCCASIONS[occasion].includes(item.occasion)) continue;
    const reasons = [], over = item.price - budget;
    let score = 50;
    if (over <= 0) reasons.push('Within your budget');
    else {
      score = round(50 * Math.max(0, 1 - over / budget));
      reasons.push(`₹${over.toLocaleString('en-US')} over your budget`);
    }
    const liked = item.colours.find((colour) => colours.includes(colour));
    if (liked) { score += 30; reasons.push(`Comes in ${liked}`); }
    if (garments.includes(item.garment)) { score += 20; reasons.push(item.garment === 'trousers' ? 'Trousers' : `A ${item.garment}`); }
    found.push({ ...item, score, reasons });
  }
  const affordable = found.filter((item) => item.price <= budget);
  // If nothing fits, show the few that come closest rather than an empty page
  const chosen = affordable.length ? affordable : [...found].sort(SORTS.price).slice(0, 4);
  return { items: chosen.sort(SORTS[sort]), within_budget: affordable.length > 0 };
}

export function search(text, wearer = null) {
  const words = text.toLowerCase().split(/\s+/).filter(Boolean);
  if (!words.length) return [];
  return ITEMS.filter((item) => {
    const about = [item.name, item.shop, item.garment, item.occasion, ...item.colours].join(' ').toLowerCase();
    return (!wearer || item.for === wearer) && words.every((word) => about.includes(word));
  });
}

/** Stands in for the server, so the page itself stays unchanged. */
export async function answer(url, { body } = {}) {
  const reply = (ok, data) => ({ ok, json: async () => structuredClone(data) });
  const { pathname, searchParams } = new URL(url, location.href);
  if (pathname.endsWith('/api/search')) return reply(true, { items: search((searchParams.get('q') || '').slice(0, 80)) });
  const question = JSON.parse(body);
  if (!Number.isInteger(question.budget) || question.budget < 1 || question.budget > 1000000) return reply(false, { error: 'The budget must be from ₹1 to ₹1,000,000.' });
  return reply(true, recommend(question));
}
