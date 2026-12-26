const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');

function sourceBetween(start, end) {
  const from = html.indexOf(start);
  const to = html.indexOf(end, from + start.length);
  assert.notEqual(from, -1, `Missing start anchor: ${start}`);
  assert.notEqual(to, -1, `Missing end anchor: ${end}`);
  return html.slice(from, to);
}

const context = vm.createContext({
  rtStopNameHTML: value => String(value),
  rtDelaySpan: () => ''
});
vm.runInContext(sourceBetween('function escapeHtml(', 'setStatus(stops.length'), context);
vm.runInContext(sourceBetween('function dfrTrainNumberText(', 'function rtJnyHTML('), context);
vm.runInContext(sourceBetween('function rtJnyHTML(', 'function rtTimeCols('), context);

test('formats approved numeric ICE and IC train numbers', () => {
  assert.equal(context.dfrTrainNumberText('ICE 28', '000506'), 'Zug-Nr. 506');
  assert.equal(context.dfrTrainNumberText('ICE 22', '001277'), 'Zug-Nr. 1277');
  assert.equal(context.dfrTrainNumberText('IC 20', '000004'), 'Zug-Nr. 4');
  assert.equal(context.dfrTrainNumberText('ice 42', '000619'), 'Zug-Nr. 619');
});

test('keeps unapproved, missing, alphanumeric and duplicate values unchanged', () => {
  assert.equal(context.dfrTrainNumberText('RE7', '011280'), '');
  assert.equal(context.dfrTrainNumberText('RB71', '081890'), '');
  assert.equal(context.dfrTrainNumberText('22', '000123'), '');
  assert.equal(context.dfrTrainNumberText('RJ 27', '000174'), '');
  assert.equal(context.dfrTrainNumberText('ICE 28', ''), '');
  assert.equal(context.dfrTrainNumberText('ICE 28', null), '');
  assert.equal(context.dfrTrainNumberText('ICE 28', 'ICE 506'), '');
  assert.equal(context.dfrTrainNumberText('ICE 28', '0695'), 'Zug-Nr. 695');
  assert.equal(context.dfrTrainNumberText('ICE 506', '000506'), '');
  assert.equal(context.dfrTrainNumberText('IC 4', '000004'), '');
});

test('renders escaped opt-in HTML only when a display value exists', () => {
  assert.equal(
    context.dfrTrainNumberHTML('ICE 28', '000506'),
    '<span class="rtnsub"> · Zug-Nr. 506</span>'
  );
  assert.equal(
    context.dfrTrainNumberHTML('ICE 28', '000506', 'dfrtn'),
    '<span class="dfrtn"> · Zug-Nr. 506</span>'
  );
  assert.equal(context.dfrTrainNumberHTML('RE7', '011280'), '');
});

test('adds the train number to journey leg rendering', () => {
  const sec = {
    line: 'ICE 28', trainNumber: '000506', dir: 'Kiel Hbf',
    from: 'Hamburg Hbf', to: 'Kiel Hbf', dep: '19:28', arr: '20:34',
    depP: '19:28', arrP: '20:34'
  };
  const rendered = context.rtJnyHTML(sec, '', '', '', '', '', '');
  assert.match(rendered, /ICE 28/);
  assert.match(rendered, /Zug-Nr\. 506/);
  const regional = context.rtJnyHTML({ ...sec, line: 'RE7', trainNumber: '011280' }, '', '', '', '', '', '');
  assert.doesNotMatch(regional, /Zug-Nr\./);
});

test('requests train numbers in routing and departure queries', async () => {
  const queryContext = vm.createContext({ drouteVM: () => '' });
  vm.runInContext(sourceBetween('function drouteQuery(', 'async function drouteSearch('), queryContext);
  const query = queryContext.drouteQuery(
    { lat: 53.55285, lon: 10.00716 },
    { lat: 54.31499, lon: 10.13198 },
    { date: '20261226', time: '193000' }
  );
  assert.match(query, /&day=20261226&limit=8&trainNumbers=1/);

  let requestedUrl = '';
  const boardContext = vm.createContext({
    drouteURL: () => 'delfirouting.php',
    packDateKey: () => '20261226',
    apiFetch: async (kind, url) => {
      requestedUrl = url;
      return { json: async () => ({ ok: true, deps: [{ line: 'ICE 28', trainNumber: '000506', dep: '19:28', depMin: 1168, trip: 1010358 }] }) };
    }
  });
  vm.runInContext(sourceBetween('async function packDfrEntries(', 'function packDirMatch('), boardContext);
  const entries = await boardContext.packDfrEntries({ lat: 53.55285, lon: 10.00716 }, 0, '19:00', 180);
  assert.match(requestedUrl, /&limit=200&trainNumbers=1$/);
  assert.equal(entries[0].trainNumber, '000506');
});

test('preserves the raw train number while converting routing legs', () => {
  const legContext = vm.createContext({ hafasAbsMs: () => null });
  vm.runInContext(sourceBetween('function drouteConnOf(', 'function routeWalkDedupe('), legContext);
  const connection = legContext.drouteConnOf({
    dep: '19:28', arr: '20:34', dur: 66, chg: 0,
    legs: [{
      k: 'jny', line: 'ICE 28', trainNumber: '000506', dir: 'Kiel Hbf',
      from: 'Hamburg Hbf', to: 'Kiel Hbf', dep: '19:28', arr: '20:34',
      tid: 1010358, stops: []
    }]
  }, '20261226', null, null);
  assert.equal(connection.secs[0].line, 'ICE 28');
  assert.equal(connection.secs[0].trainNumber, '000506');
});
