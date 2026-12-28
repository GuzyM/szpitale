'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const core = require('../src/core.js');

const example = { volume: 10, revenue: 0.30, fixed: 1, variable: 0.20, days: 1,
  dayCost: 0, targetDays: 1, targetVariable: 0.20 };

test('only explicit decimal values and correctly grouped Polish amounts are accepted', () => {
  for (const bad of [[1], {}, true, '0x10', '1 2', '1\t2', '99,9 9', '1e500', '1e-500']) {
    assert.equal(core.numeric(bad), null);
  }
  assert.equal(core.numeric(' 1\u00a0234\u202f567,80 '), 1234567.8);
  assert.equal(core.numeric('0,0'), 0);
  assert.equal(core.numeric('.25'), 0.25);
  assert.equal(core.numeric('1e-2'), 0.01);
});

test('bad coefficients and overflow do not produce transferable amounts', () => {
  const group = { ordinary: 4352 };
  for (const bad of [null, {}, [null], [false], [{ operation: 'sum', value: [1] }]]) {
    assert.equal(core.tariff(group, 'ordinary', 1.96, bad), null);
  }
  assert.equal(core.tariff(group, 'ordinary', 1e307), null);
  assert.equal(core.combinedFactor(Array(2).fill({ value: 1e200, operation: 'multiply' })), null);
  assert.equal(core.scenario({ ...example, volume: Number.MAX_SAFE_INTEGER + 1 }), null);
  assert.equal(core.scenario({ ...example, days: 1e308, dayCost: 1000 }), null);
  assert.equal(core.scenario(null), null);
  assert.equal(core.payroll([{ id: '1', coefficient: 1.45 }],
    { previousBase: 0, currentBase: 1e308, oncost: 0, headcounts: { 1: 1 } }), null);
});

test('exact break-even with decimals avoids an extra admission and a phantom loss', () => {
  const result = core.scenario(example);
  assert.equal(result.breakEven, 10);
  assert.equal(result.current, 0);
  assert.equal(result.target, 0);
  assert.equal(result.margin, 0);
  assert.equal(core.scenario({ ...example, fixed: 1.001 }).breakEven, 11);
  const fractional = core.scenario({ ...example, dayCost: 0.10, days: 1.25, targetDays: 0.75 });
  assert.equal(fractional.targetUnit, 0.275);
  assert.equal(fractional.breakEven, 40);
  assert.equal(fractional.impact, 0.5);
  assert.equal(fractional.freedDays, 5);
  assert.equal(core.scenario({ ...example, dayCost: 0.10 }).breakEven, null);
});

test('half grosz is rounded up on each base before FTE multiplication', () => {
  const p = core.payroll([{ id: '1', coefficient: 1.45 }],
    { previousBase: '8000,90', currentBase: 8001, oncost: 0, headcounts: { 1: 10 } });
  assert.equal(p.rows[0].before, 11601.31);
  assert.equal(p.rows[0].after, 11601.45);
  assert.equal(core.roundMoney(p.monthly), 1.4);
  assert.equal(core.roundMoney(1.005), 1.01);
  assert.equal(core.roundMoney(1.00499), 1);
  assert.equal(core.roundMoney(1e-7), 0);
  assert.equal(core.roundMoney(0), 0);
  const tariff = core.tariff({ ordinary: 11137 }, 'ordinary', 1.95, [{ value: 1.1, operation: 'multiply' }]);
  assert.equal(tariff.total, 23888.865);
  assert.equal(core.roundMoney(tariff.total), 23888.87);
});

test('unique mixed-case list references resolve to the original key exactly once', () => {
  const blocks = {
    E23G: { references: [{ code: 'E4B' }, { code: 'E4b' }] },
    E4b: { kind: 'list', segments: [{ type: 'list', system: 'ICD-9', items: ['36.070 Stent'] }] }
  };
  assert.deepEqual(core.referencedBlocks('E23G', blocks).map(([k]) => k), ['E23G', 'E4b']);
  const search = core.createSearch([{ code: 'E23G', name: 'Test' }], blocks);
  assert.equal(search('36.070', 'procedure')[0].group.code, 'E23G');
  const ambiguous = { ...blocks, e4b: { kind: 'list' } };
  assert.deepEqual(core.referencedBlocks('E4B', ambiguous), []);
  assert.equal(core.referencedBlocks('E4b', ambiguous)[0][0], 'E4b');
});

const KEY = 'hospitalapp-workspace-v2';
const source = fs.readFileSync(path.resolve(__dirname, '../src/storage.js'), 'utf8');

function storage(data) {
  const window = {};
  vm.runInNewContext(source, { window, localStorage: {
    getItem: key => data.get(key) ?? null,
    setItem: (key, value) => data.set(key, value)
  } });
  return window.HospitalStorage;
}

test('invalid workspace contents survive unrelated UI autosaves', () => {
  for (const raw of ['{', 'null', '[]', '']) {
    const data = new Map([[KEY, raw]]);
    const store = storage(data);
    const state = store.initial();
    assert.equal(store.available, false);
    assert.equal(store.save({ ...state, price: 2 }), false);
    assert.equal(data.get(KEY), raw);
  }
});

test('a stale tab does not overwrite a newer workspace or undo a manual clear', () => {
  const data = new Map();
  const a = storage(data), b = storage(data);
  const first = a.initial(), second = b.initial();
  first.notes.push({ id: 'one', text: 'Example' });
  assert.equal(a.save(first), true);
  assert.equal(b.save(second), false);
  assert.equal(b.available, false);
  assert.equal(b.initial().notes[0].text, 'Example');
  assert.equal(a.save(first), true);
  data.clear();
  assert.equal(a.save(first), false);
  assert.equal(data.has(KEY), false);
});

test('damaged coefficient rows stay editable without silently discounting or charging', () => {
  const valid = { operation: 'multiply', value: '1.2' };
  const saved = { coefficients: { N01: [null, valid] } };
  const legacy = { coefficientsByGroup: { N01: [null, { combination: 'multiply', value: '1.2' }] } };
  for (const [key, state] of [[KEY, saved], ['hospitalapp-jgp-v05', legacy]]) {
    const store = storage(new Map([[key, JSON.stringify(state)]]));
    const input = store.initial();
    const rows = input.coefficients.N01;
    assert.equal(rows[0].value, '');
    assert.equal(core.combinedFactor(rows), null);
    rows.shift();
    assert.equal(core.combinedFactor(rows), 1.2);
    assert.equal(store.save(input), true);
  }
});
