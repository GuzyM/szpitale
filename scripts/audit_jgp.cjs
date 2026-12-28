'use strict';
// Report structural issues only. The NFZ annex must decide ambiguous links.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const core = require('../src/core.js');
const root = path.join(__dirname, '..');
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
const sandbox = vm.createContext({ window: {} });
for (const [,file] of html.matchAll(/<script src="(data\/jgp-(?:data|characteristics)-(?:meta|\d{2})\.js)" defer>/g)) {
  vm.runInContext(fs.readFileSync(path.join(root, file), 'utf8'), sandbox, { filename:file });
}
const {groups,meta} = sandbox.window.JGP_CATALOG;
const {blocks} = sandbox.window.JGP_CHARACTERISTICS;
const reachable = new Set();
const unresolved = [];
let refs = 0, aliases = 0;
for (const group of groups) {
  for (const [key] of core.referencedBlocks(group.code,blocks)) reachable.add(key);
  for (const ref of blocks[group.code].references || []) {
    refs++;
    if (Object.hasOwn(blocks, ref.code)) continue;
    if (core.referencedBlocks(ref.code, blocks).length) aliases++;
    else unresolved.push([group.code,ref.code]);
  }
}
const lists = Object.keys(blocks).filter(key=>blocks[key].kind==='list');
const orphans = lists.filter(key=>!reachable.has(key));
const entries = orphans.reduce((sum,key)=>sum+blocks[key].segments.reduce(
  (n,segment)=>n+(segment.type==='list'?segment.items.length:0),0),0);
const report = {order:meta.orderNumber, groups:groups.length, references:refs, aliases,
  unresolved:unresolved.length, groupsToReview:new Set(unresolved.map(row=>row[0])).size,
  lists:lists.length, unreachableLists:orphans.length, entriesInUnreachableLists:entries};
if (process.argv.includes('--details')) Object.assign(report,{orphans, unresolvedPairs:unresolved});
console.log(JSON.stringify(report,null,2));
