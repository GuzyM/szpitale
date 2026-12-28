/* Pure calculation and search functions. No network or browser state. */
(function (root) {
  'use strict';
  const modes = { ordinary: 'Hospitalizacja', planned: 'Hospitalizacja planowa', oneDayTreatment: 'Leczenie jednego dnia', under12h: 'Pobyt do 12 godzin', sameDay: 'Przyjęcie i wypis tego samego dnia', oneDayHosp: 'Hospitalizacja 1-dniowa', twoDayHosp: 'Hospitalizacja 2-dniowa' };
  const normalize = value => String(value ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/ł/g, 'l').replace(/Ł/g, 'L').toLowerCase().trim();
  function numeric(value) {
    if (typeof value === 'number') return Number.isFinite(value) ? value : null;
    if (typeof value !== 'string') return null;
    const text = value.trim();
    // Accept Polish thousands separators, but never silently join misplaced digits.
    if (!/^[+-]?(?:(?:\d+|\d{1,3}(?:[ \u00a0\u202f]\d{3})+)(?:[.,]\d*)?|[.,]\d+)(?:e[+-]?\d+)?$/i.test(text)) return null;
    const n = Number(text.replace(/\s/g, '').replace(',', '.'));
    if (!Number.isFinite(n) || (n === 0 && /[1-9]/.test(text.split(/e/i)[0]))) return null;
    return n;
  }
  function nonnegative(value) { const n = numeric(value); return n !== null && n >= 0 ? n : null; }
  // Use one integer scale for decimal inputs. Keep fractional days and unit costs
  // intact until the last operation, especially at exact break-even thresholds.
  function scaled(values) {
    const parts = values.map(value => {
      const [mantissa, exponent = 0] = String(value).split('e');
      const [whole, fraction = ''] = mantissa.split('.');
      return { digits: BigInt(whole + fraction), places: fraction.length - Number(exponent) };
    });
    const places = Math.max(0, ...parts.map(p => p.places));
    return [places, ...parts.map(p => p.digits * 10n ** BigInt(places - p.places))];
  }
  function roundMoney(amount, factor = 1) {
    if (!Number.isFinite(amount) || !Number.isFinite(factor)) return null;
    const [places, a, b] = scaled([amount, factor]);
    const divisor = 10n ** BigInt(2 * places);
    const product = a * b * 100n;
    const half = divisor / 2n;
    const cents = (product + (product < 0n ? -half : half)) / divisor;
    const result = Number(`${cents}e-2`);
    return Number.isFinite(result) ? result : null;
  }
  function decimalProduct(left, right) {
    const [places, a, b] = scaled([left, right]);
    return Number(`${a * b}e-${2 * places}`);
  }
  function availableModes(group) {
    if (!group) return [];
    return Object.entries(modes).filter(([key]) => nonnegative(group[key]) !== null && !(group.catalogVariant === '1ae' && key === 'ordinary'));
  }
  function combinedFactor(rows = []) {
    if (!Array.isArray(rows)) return null;
    let additive = 1, multiplier = 1;
    for (const row of rows) {
      const value = nonnegative(row?.value);
      if (value === null || value === 0 || !['sum', 'multiply'].includes(row.operation)) return null;
      if (row.operation === 'sum') {
        const [places, a, b] = scaled([additive, value]);
        additive = Number(`${a + b - 10n ** BigInt(places)}e-${places}`);
      } else multiplier = decimalProduct(multiplier, value);
      if (!Number.isFinite(additive) || !Number.isFinite(multiplier)) return null;
    }
    const factor = decimalProduct(additive, multiplier);
    return additive >= 0 && multiplier > 0 && Number.isFinite(factor) ? factor : null;
  }
  function tariff(group, mode, price, rows = []) {
    if (!availableModes(group).some(([key]) => key === mode)) return null;
    const points = nonnegative(group[mode]), rate = nonnegative(price), factor = combinedFactor(rows);
    if (points === null || rate === null || factor === null) return null;
    const base = decimalProduct(points, rate);
    if (!Number.isFinite(base)) return null;
    const total = decimalProduct(base, factor);
    return Number.isFinite(total) ? { points, rate, factor, base, total } : null;
  }
  function scenario(input) {
    const keys = ['volume', 'revenue', 'fixed', 'variable', 'days', 'dayCost', 'targetDays', 'targetVariable'];
    const v = Object.fromEntries(keys.map(key => [key, nonnegative(input?.[key])]));
    if (Object.values(v).some(x => x === null) || v.volume <= 0 || !Number.isSafeInteger(v.volume)) return null;
    const [places, revenue, fixed, variable, days, dayCost, targetDays, targetVariable] =
      scaled([v.revenue, v.fixed, v.variable, v.days, v.dayCost, v.targetDays, v.targetVariable]);
    const scale = 10n ** BigInt(places), volume = BigInt(v.volume);
    const amount = units => Number(`${units}e-${2 * places}`);
    const currentUnit = variable * scale + days * dayCost;
    const targetUnit = targetVariable * scale + targetDays * dayCost;
    const contribution = revenue * scale - targetUnit;
    const current = volume * (revenue * scale - currentUnit) - fixed * scale;
    const target = volume * contribution - fixed * scale;
    const breakEven = contribution > 0n ? Number((fixed * scale + contribution - 1n) / contribution) : null;
    if (breakEven !== null && !Number.isSafeInteger(breakEven)) return null;
    const result = { ...v, currentUnit: amount(currentUnit), targetUnit: amount(targetUnit),
      current: amount(current), target: amount(target), impact: amount(target - current),
      freedDays: amount((days - targetDays) * volume * scale), breakEven,
      margin: v.revenue > 0 ? amount(target) / v.volume / v.revenue * 100 : null };
    return Object.values(result).every(n => n === null || Number.isFinite(n)) ? result : null;
  }
  function payroll(groups, input) {
    if (!input || !Array.isArray(groups)) return null;
    const previous = nonnegative(input.previousBase), current = nonnegative(input.currentBase), oncost = nonnegative(input.oncost);
    if (previous === null || current === null || oncost === null) return null;
    const rows = groups.map(g => {
      const coefficient = nonnegative(g?.coefficient);
      if (coefficient === null) return null;
      const fte = nonnegative(input.headcounts?.[g.id] ?? 0);
      if (fte === null) return null;
      const before = roundMoney(previous, coefficient), after = roundMoney(current, coefficient);
      if (before === null || after === null) return null;
      return { ...g, fte, before, after, delta: roundMoney(after - before) * fte * (input.includeOncost ? 1 + oncost / 100 : 1) };
    });
    if (rows.some(x => x === null)) return null;
    const monthly = rows.reduce((sum, r) => sum + r.delta, 0);
    const fte = rows.reduce((sum, r) => sum + r.fte, 0);
    if (!Number.isFinite(monthly * 12) || !Number.isFinite(fte)) return null;
    return { rows, monthly, annual: monthly * 12, secondHalf: monthly * 6, fte };
  }
  // The importer uppercases references but some NFZ list keys retain mixed case.
  // Preserve the actual key for lazy rendering and never guess on a collision.
  const listKeys = new WeakMap();
  function blockKey(code, blocks) {
    if (Object.hasOwn(blocks, code)) return code;
    if (!listKeys.has(blocks)) {
      const aliases = new Map();
      for (const key of Object.keys(blocks)) {
        const upper = key.toUpperCase();
        aliases.set(upper, aliases.has(upper) || blocks[key].kind !== 'list' ? null : key);
      }
      listKeys.set(blocks, aliases);
    }
    return listKeys.get(blocks).get(String(code).toUpperCase());
  }
  function referencedBlocks(code, blocks) {
    const seen = new Set(), queue = [code], result = [];
    while (queue.length) {
      const current = blockKey(queue.shift(), blocks);
      if (!current || seen.has(current)) continue;
      seen.add(current);
      const b = blocks[current];
      if (!b) continue;
      result.push([current, b]);
      (b.references || []).forEach(r => queue.push(r.code));
    }
    return result;
  }
  function createSearch(groups, blocks) {
    const direct = groups.map(g => ({ group: g, text: normalize(`${g.code} ${g.name} ${g.productCode}`) }));
    const medical = new Map();
    return function search(query, mode = 'group', section = '') {
      const q = normalize(query);
      if (mode === 'group') return direct.filter(x => (!section || x.group.section === section) && (!q || x.text.includes(q)))
        .sort((a, b) => Number(normalize(b.group.code) === q) - Number(normalize(a.group.code) === q)).map(x => ({ group: x.group, context: x.group.section }));
      if (!q) return [];
      const system = mode === 'diagnosis' ? 'ICD-10' : 'ICD-9';
      if (!medical.has(system)) medical.set(system, groups.map(group => ({ group, entries: referencedBlocks(group.code, blocks).flatMap(([, b]) => (b.segments || []).filter(s => s.type === 'list' && s.system === system).flatMap(s => s.items)).map(text => ({ text, normalized: normalize(text) })) })));
      return medical.get(system).filter(x => !section || x.group.section === section).flatMap(x => {
        const entry = x.entries.find(e => e.normalized.includes(q));
        return entry ? [{ group: x.group, context: entry.text }] : [];
      });
    };
  }
  function freshness(timestamp, now = Date.now(), hours = 36) {
    const date = Date.parse(timestamp);
    return Number.isFinite(date) && date <= now + 300000 && now - date <= hours * 3600000;
  }
  function csv(rows) {
    return '\ufeff' + rows.map(row => row.map(value => {
      let s = String(value ?? '');
      if (/^[\s]*[=+@-]/.test(s) && typeof value !== 'number') s = "'" + s;
      return '"' + s.replace(/"/g, '""') + '"';
    }).join(';')).join('\r\n');
  }
  const api = { modes, normalize, numeric, nonnegative, roundMoney, availableModes, combinedFactor, tariff, scenario, payroll, referencedBlocks, createSearch, freshness, csv };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.HospitalCore = api;
})(typeof window !== 'undefined' ? window : globalThis);
