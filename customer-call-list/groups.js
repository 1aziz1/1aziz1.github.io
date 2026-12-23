// The same rules as groups.sql, for people who load their own file in the page.
// tests/cases.csv is checked against both versions, so they cannot drift apart.
const DAY = 86400000;

function median(list) {
  const s = [...list].sort((a, b) => a - b), m = s.length >> 1;
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
}

// sales: [{ customer, day: 'YYYY-MM-DD', amount }]
export function groupCustomers(sales, today) {
  const people = new Map();
  for (const s of sales) {
    if (s.day > today) continue;
    if (!people.has(s.customer)) people.set(s.customer, new Map());
    const days = people.get(s.customer);
    days.set(s.day, (days.get(s.day) || 0) + s.amount);          // same day = one visit
  }
  return [...people].map(([customer, byDay]) => {
    const days = [...byDay.keys()].sort(), stamps = days.map(d => Date.parse(d) / DAY);
    const gaps = stamps.slice(1).map((d, i) => d - stamps[i]);
    const usualGap = Math.max(gaps.length ? median(gaps) : 0, 7);
    const silent = Date.parse(today) / DAY - stamps.at(-1), visits = days.length;
    const segment = visits >= 3
      ? silent <= 2 * usualGap ? 'On schedule' : silent <= 4 * usualGap ? 'Late' : 'Gone quiet'
      : silent <= 90 ? 'New' : 'Tried once or twice';
    return { customer, visits, last: days.at(-1), silent, usualGap, segment, spent: [...byDay.values()].reduce((a, b) => a + b, 0) };
  });
}
