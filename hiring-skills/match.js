// Which tool should you learn next? Pure functions, no page code, so they can be tested.
// recent: one list of skill numbers per job post. have: Set of skill numbers you know.
export const FIT = 0.6;          // you fit a job when you know at least 60% of its tools

export const fits = (post, have) => post.filter(s => have.has(s)).length / post.length >= FIT - 1e-9;
export const countFits = (recent, have) => recent.filter(p => fits(p, have)).length;

export function nextSkills(recent, have, total) {
  const now = countFits(recent, have), out = [];
  for (let s = 0; s < total; s++) {
    if (have.has(s)) continue;
    const gain = countFits(recent, new Set([...have, s])) - now;
    if (gain > 0) out.push({ skill: s, gain });
  }
  return out.sort((a, b) => b.gain - a.gain || a.skill - b.skill);
}
