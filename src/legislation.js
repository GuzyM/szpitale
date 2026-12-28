/* Shared by the UI and service worker. Never replace a complete snapshot with a broken feed. */
(function (root) {
  'use strict';
  function valid(data) {
    if (!data || !data.meta || !Array.isArray(data.items) || !data.items.length) return false;
    const { checkedAt, projectCount } = data.meta;
    if (typeof checkedAt !== 'string' || !Number.isFinite(Date.parse(checkedAt))) return false;
    if (projectCount !== undefined && projectCount !== data.items.length) return false;
    const ids = new Set();
    for (const row of data.items) {
      if (typeof row?.id !== 'string' || !row.id.trim() || ids.has(row.id)
          || typeof row.title !== 'string' || !row.title.trim()) return false;
      ids.add(row.id);
    }
    return true;
  }
  function archived(row) {
    return row.archived === true || row.id.startsWith('rcl-');
  }
  function accepts(next, prior) {
    if (!valid(next)) return false;
    if (!prior || !valid(prior)) return true;
    if (Date.parse(next.meta.checkedAt) < Date.parse(prior.meta.checkedAt)) return false;
    if (prior.meta.sourceAsOf && (!next.meta.sourceAsOf || next.meta.sourceAsOf < prior.meta.sourceAsOf)) return false;
    const ids = new Set(next.items.map(row => row.id));
    return prior.items.every(row => ids.has(row.id));
  }
  root.HospitalLegislation = { valid, archived, accepts };
})(globalThis);
