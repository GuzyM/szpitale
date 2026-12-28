(function (root) {
  'use strict';
  const KEY = 'hospitalapp-workspace-v2';
  const record = value => value !== null && typeof value === 'object' && !Array.isArray(value);
  let available = true, lastRead;
  function read(key, fallback) {
    try {
      const raw = localStorage.getItem(key);
      const value = raw === null ? fallback : JSON.parse(raw);
      if (key === KEY) {
        if (!record(value)) { available = false; return fallback; }
        lastRead = raw;
      }
      return value;
    } catch {
      if (key === KEY) available = false;
      return fallback;
    }
  }
  function coefficientRows(rows, legacy = false) {
    // Keep an invalid row editable. Dropping it would silently reprice the group.
    return (Array.isArray(rows) ? rows : [null]).map(row => {
      const operation = legacy ? (row?.combination === 'multiply' ? 'multiply' : 'sum') : row?.operation;
      if (!record(row) || !['multiply', 'sum'].includes(operation)
          || !['number', 'string'].includes(typeof row.value)) return { value: '', operation: 'multiply' };
      return legacy ? { value: row.value, operation, name: row.name || '' } : row;
    });
  }
  function initial() {
    available = true;
    lastRead = undefined;
    const old = read('hospitalapp-jgp-v06', null) || read('hospitalapp-jgp-v05', {}) || {};
    const saved = read(KEY, {}) || {};
    const notes = read('hospitalapp-local-notes-v1', []);
    const preferences = read('hospitalapp-mz-legislation-preferences-v1', {}) || {};
    const payroll = read('hospitalapp-payroll-impact-v09', {}) || {};
    const coefficients = {};
    for (const [code, rows] of Object.entries(old.coefficientsByGroup || {})) {
      if (!Array.isArray(rows) || old.coefficientEnabledByGroup?.[code] === false) continue;
      coefficients[code] = coefficientRows(rows, true);
    }
    const value = { favorites: [], compare: [], scenarios: [], price: old.customPrice ?? '', selected: old.groupCode || null,
      coefficients, notes: Array.isArray(notes) ? notes : [], preferences, payroll, ...saved };
    value.coefficients = record(value.coefficients)
      ? Object.fromEntries(Object.entries(value.coefficients).map(([code, rows]) => [code, coefficientRows(rows)]))
      : {};
    value.scenarios = Array.isArray(value.scenarios) ? value.scenarios.filter(s => s && typeof s.id === 'string' && record(s.input)).slice(0,30) : [];
    value.notes = Array.isArray(value.notes) ? value.notes.filter(n => n && typeof n.id === 'string' && (typeof n.text === 'string' || typeof n.content === 'string')) : [];
    if (!value.scenarioDraft || typeof value.scenarioDraft !== 'object' || Array.isArray(value.scenarioDraft)) value.scenarioDraft = {};
    return value;
  }
  function save(value) {
    try {
      // Do not overwrite an unreadable workspace or newer changes in another tab.
      if (lastRead === undefined || localStorage.getItem(KEY) !== lastRead) {
        available = false;
        return false;
      }
      const raw = JSON.stringify(value);
      localStorage.setItem(KEY, raw);
      lastRead = raw;
      available = true;
      return true;
    } catch { available = false; return false; }
  }
  root.HospitalStorage = { initial, save, get available() { return available; } };
})(window);
