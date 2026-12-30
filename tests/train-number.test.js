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
  rtDelaySpan: () => '',
  routeCdChipHTML: () => '',
  hhmmAbsMs: () => null
});
vm.runInContext(sourceBetween('function escapeHtml(', 'setStatus(stops.length'), context);
vm.runInContext(sourceBetween('function dfrRailLabel(', 'function rtJnyHTML('), context);
vm.runInContext(sourceBetween('function rtJnyHTML(', 'function rtTimeCols('), context);

test('formats long-distance and regional rail train numbers', () => {
  assert.equal(context.dfrTrainNumberText('ICE 28', '000506'), 'Zug-Nr. 506');
  assert.equal(context.dfrTrainNumberText('ice 42', '000619'), 'Zug-Nr. 619');
  assert.equal(context.dfrTrainNumberText('IC 20', '000004'), 'Zug-Nr. 4');
  assert.equal(context.dfrTrainNumberText('RE7', '011280'), 'Zug-Nr. 11280');
  assert.equal(context.dfrTrainNumberText('RB71', '081890'), 'Zug-Nr. 81890');
  assert.equal(context.dfrTrainNumberText('S2', '042005'), 'Zug-Nr. 42005');
  assert.equal(context.dfrTrainNumberText('EC 6', '000123'), 'Zug-Nr. 123');
  assert.equal(context.dfrTrainNumberText('20N', '000471'), 'Zug-Nr. 471');
  assert.equal(context.dfrTrainNumberText('EN', '000325'), 'Zug-Nr. 325');
});

test('keeps duplicate, missing, alphanumeric and uncertain values unchanged', () => {
  assert.equal(context.dfrTrainNumberText('ICE 506', '000506'), '');
  assert.equal(context.dfrTrainNumberText('IC 4', '000004'), '');
  assert.equal(context.dfrTrainNumberText('ICE 28', ''), '');
  assert.equal(context.dfrTrainNumberText('ICE 28', null), '');
  assert.equal(context.dfrTrainNumberText('ICE 28', 'ICE 506'), '');
  assert.equal(context.dfrTrainNumberText('AKN', '068157'), '');
  assert.equal(context.dfrTrainNumberText('743', '3743802'), '');
  assert.equal(context.dfrTrainNumberText('N22', '000123'), '');
  assert.equal(context.dfrTrainNumberText('N7109', '000123'), '');
});

test('adds only new public route numbers and preserves their strings', () => {
  assert.equal(context.dfrServiceNumbersText('Frankfurt - Lyon', null, '122'), 'Linie 122');
  assert.equal(context.dfrServiceNumbersText('Frankfurt - Strasbourg - Zurich', null, '108'), 'Linie 108');
  assert.equal(context.dfrServiceNumbersText('Amsterdam/Groningen/Essen - Mun', null, '027'), 'Linie 027');
  assert.equal(context.dfrServiceNumbersText('Kiel - Hamburg - Frankfurt - Strasbourg', null, '198'), 'Linie 198');
  assert.equal(context.dfrServiceNumbersText('Zagreb - Munich - Frankfurt', null, '900'), 'Linie 900');
  assert.equal(context.dfrServiceNumbersText('Wroclaw - Berlin - Mannheim', null, '1326'), 'Linie 1326');
  assert.equal(context.dfrServiceNumbersText('Prague - Paris', null, '109'), 'Linie 109');
  assert.equal(context.dfrServiceNumbersText('Prague - Paris', null, 'N7109'), 'Linie N7109');
  assert.equal(context.dfrServiceNumbersText('Prague - Nuremberg - Paris', null, 'N109'), 'Linie N109');
  assert.equal(context.dfrServiceNumbersText('22', null, '22'), '');
  assert.equal(context.dfrServiceNumbersText('N7109', null, 'N7109'), '');
  assert.equal(context.dfrServiceNumbersText('ICE 28', '000506', '28'), 'Zug-Nr. 506');
  assert.equal(context.dfrServiceNumbersText('RE7', '011290', 'RE7'), 'Zug-Nr. 11290');
  assert.equal(context.dfrServiceNumbersText('743', '3743802', '743'), '');
  assert.equal(context.dfrServiceNumbersText('Frankfurt - Lyon', null, null), '');
});

test('renders escaped opt-in HTML only when a display value exists', () => {
  assert.equal(
    context.dfrServiceNumbersHTML('ICE 28', '000506', '28'),
    '<span class="rtnsub"> · Zug-Nr. 506</span>'
  );
  assert.equal(
    context.dfrServiceNumbersHTML('RE7', '011290', 'RE7', 'dfrtn'),
    '<span class="dfrtn"> · Zug-Nr. 11290</span>'
  );
  assert.equal(
    context.dfrServiceNumbersHTML('Frankfurt - Lyon', null, '<b>122</b>'),
    '<span class="rtnsub"> · Linie &lt;b&gt;122&lt;/b&gt;</span>'
  );
  assert.equal(context.dfrServiceNumbersHTML('743', '3743802', '743'), '');
});

test('adds train and route numbers to journey leg rendering', () => {
  const sec = {
    line: 'ICE 28', trainNumber: '000506', routeNumber: '28', dir: 'Kiel Hbf',
    from: 'Hamburg Hbf', to: 'Kiel Hbf', dep: '19:28', arr: '20:34',
    depP: '19:28', arrP: '20:34'
  };
  const rendered = context.rtJnyHTML(sec, '', '', '', '', '', '');
  assert.match(rendered, /ICE 28/);
  assert.match(rendered, /Zug-Nr\. 506/);
  assert.doesNotMatch(rendered, /Linie 28/);
  const regional = context.rtJnyHTML({ ...sec, line: 'RE7', trainNumber: '011280', routeNumber: 'RE7' }, '', '', '', '', '', '');
  assert.match(regional, /Zug-Nr\. 11280/);
  const coach = context.rtJnyHTML({ ...sec, line: 'Frankfurt - Lyon', trainNumber: null, routeNumber: '122' }, '', '', '', '', '', '');
  assert.match(coach, /Linie 122/);
  const bus = context.rtJnyHTML({ ...sec, line: '743', trainNumber: '3743802', routeNumber: '743' }, '', '', '', '', '', '');
  assert.doesNotMatch(bus, /3743802|Zug-Nr\.|Linie 743/);
});

test('requests both number types in routing and departure queries', async () => {
  const queryContext = vm.createContext({ drouteVM: () => '' });
  vm.runInContext(sourceBetween('function drouteQuery(', 'async function drouteSearch('), queryContext);
  const query = queryContext.drouteQuery(
    { lat: 53.55285, lon: 10.00716 },
    { lat: 54.31499, lon: 10.13198 },
    { date: '20261226', time: '193000' }
  );
  assert.match(query, /&day=20261226&limit=8&trainNumbers=1&routeNumbers=1/);

  let requestedUrl = '';
  const boardContext = vm.createContext({
    drouteURL: () => 'delfirouting.php',
    packDateKey: () => '20261226',
    apiFetch: async (kind, url) => {
      requestedUrl = url;
      return { json: async () => ({ ok: true, deps: [{
        line: 'Frankfurt - Lyon', routeNumber: '122', dep: '19:28', depMin: 1168, trip: 2807371
      }] }) };
    }
  });
  vm.runInContext(sourceBetween('async function packDfrEntries(', 'function packDirMatch('), boardContext);
  const entries = await boardContext.packDfrEntries({ lat: 53.55285, lon: 10.00716 }, 0, '19:00', 180);
  assert.match(requestedUrl, /&limit=200&trainNumbers=1&routeNumbers=1$/);
  assert.equal(entries[0].routeNumber, '122');
  assert.equal(entries[0].trip, 2807371);
  assert.equal(context.dfrServiceNumbersText(entries[0].line, entries[0].trainNumber, entries[0].routeNumber), 'Linie 122');
});

test('preserves raw train and route numbers while converting routing legs', () => {
  const legContext = vm.createContext({ hafasAbsMs: () => null });
  vm.runInContext(sourceBetween('function drouteConnOf(', 'function routeWalkDedupe('), legContext);
  const connection = legContext.drouteConnOf({
    dep: '19:28', arr: '20:34', dur: 66, chg: 0,
    legs: [{
      k: 'jny', line: 'ICE 28', trainNumber: '000506', routeNumber: '28', dir: 'Kiel Hbf',
      from: 'Hamburg Hbf', to: 'Kiel Hbf', dep: '19:28', arr: '20:34',
      tid: 1010358, stops: []
    }]
  }, '20261226', null, null);
  assert.equal(connection.secs[0].line, 'ICE 28');
  assert.equal(connection.secs[0].trainNumber, '000506');
  assert.equal(connection.secs[0].routeNumber, '28');
});

test('does not use an internal trip ID as a fallback number', async () => {
  const boardContext = vm.createContext({
    drouteURL: () => 'delfirouting.php',
    packDateKey: () => '20261226',
    apiFetch: async () => ({ json: async () => ({ ok: true, deps: [{
      line: 'Frankfurt - Lyon', dep: '19:28', depMin: 1168, trip: 2807371
    }] }) })
  });
  vm.runInContext(sourceBetween('async function packDfrEntries(', 'function packDirMatch('), boardContext);
  const entries = await boardContext.packDfrEntries({ lat: 53.55285, lon: 10.00716 }, 0, '19:00', 180);
  assert.equal(entries[0].routeNumber, null);
  assert.equal(context.dfrServiceNumbersText(entries[0].line, entries[0].trainNumber, entries[0].routeNumber), '');
});
