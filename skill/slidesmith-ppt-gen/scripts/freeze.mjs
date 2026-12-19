// freeze.mjs — deep-freeze helper so chapters can never mutate the theme.
export function deepFreeze(obj) {
  const seen = new Set();
  function walk(o) {
    if (o === null || typeof o !== 'object' || seen.has(o)) return o;
    seen.add(o);
    for (const k of Object.keys(o)) walk(o[k]);
    return Object.freeze(o);
  }
  return walk(obj);
}
