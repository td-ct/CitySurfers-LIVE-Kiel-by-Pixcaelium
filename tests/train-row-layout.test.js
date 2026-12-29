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

const RealDate = Date;
const fixedMs = new RealDate(2026, 11, 26, 23, 7, 0).getTime();
class MockDate extends RealDate {
  constructor(...args) {
    super(...(args.length ? args : [fixedMs]));
  }
  static now() {
    return fixedMs;
  }
}

function hafasResponse(number = '011238') {
  return {
    svcResL: [{ res: {
      jnyL: [{
        jid: '1|RE70|0|100|26122026',
        prodX: 0,
        dirTxt: 'Kiel Hbf',
        matchId: '11238',
        stbStop: { dTimeS: '230800', dPlatF: '7G-I' }
      }],
      common: { prodL: [{ name: 'RE70', number, cls: 2 }] }
    } }]
  };
}

function loadHelper(context) {
  vm.runInContext(sourceBetween('function hafasLidExtId(', 'async function dbDepartures('), context);
}

test('prefers verified HAFAS matchId and falls back to prod.number without inventing values', () => {
  const context = vm.createContext({});
  loadHelper(context);
  assert.equal(context.hafasTrainNumber({ number: '011238' }, { matchId: '11238' }), '11238');
  assert.equal(context.hafasTrainNumber({ number: 11238 }, { matchId: '99999' }), '99999');
  assert.equal(context.hafasTrainNumber({}, { matchId: '011238' }), '011238');
  assert.equal(context.hafasTrainNumber({ number: 11238 }, { matchId: '' }), '11238');
  assert.equal(context.hafasTrainNumber({ number: '011238' }, {}), '011238');
  assert.equal(context.hafasTrainNumber({}, {}), null);
  assert.equal(context.hafasTrainNumber(null, null), null);
});

test('preserves the train number in the DB departure mapping', async () => {
  const context = vm.createContext({
    dbStopOf: () => ({ lid: 'hamburg' }),
    dbNow: () => ({ date: '20261226', time: '230700' }),
    dbFetch: async () => hafasResponse(),
    dbHHMM: value => String(value).slice(0, 2) + ':' + String(value).slice(2, 4),
    dbRelMin: () => 1
  });
  loadHelper(context);
  vm.runInContext(sourceBetween('async function dbDepartures(', '/* v1.5.0 REMDEP-START'), context);
  const result = await context.dbDepartures('DB:Hamburg');
  assert.equal(result.deps[0].line, 'RE70');
  assert.equal(result.deps[0].trainNumber, '11238');
});

test('preserves the train number in the remote NAH.SH mapping', async () => {
  const context = vm.createContext({
    dbNow: () => ({ date: '20261226', time: '230700' }),
    dbFetch: async () => hafasResponse(),
    dbHHMM: value => String(value).slice(0, 2) + ':' + String(value).slice(2, 4),
    dbRelMin: () => 1
  });
  loadHelper(context);
  vm.runInContext(sourceBetween('async function rsDepsNahsh(', 'async function rsResolveVBB('), context);
  const result = await context.rsDepsNahsh({ lid: 'hamburg' });
  assert.equal(result[0].line, 'RE70');
  assert.equal(result[0].trainNumber, '11238');
});

test('preserves the train number in anchored NAH.SH board entries', async () => {
  const context = vm.createContext({
    dbFetch: async () => hafasResponse(),
    hafasJidDate: (jid, fallback) => fallback,
    hafasAbsMs: () => fixedMs + 60000,
    dbHHMM: value => String(value).slice(0, 2) + ':' + String(value).slice(2, 4)
  });
  loadHelper(context);
  vm.runInContext(sourceBetween('async function nahshBoardEntries(', '// Geplante KVG-Busabfahrten'), context);
  const result = await context.nahshBoardEntries('hamburg', new MockDate(fixedMs), '511');
  assert.equal(result[0].line, 'RE70');
  assert.equal(result[0].trainNumber, '11238');
});

test('carries the train number through the anchored departure fetch', async () => {
  const absMs = fixedMs + 60000;
  const view = {
    stop: { shortName: 'Hamburg', name: 'Hamburg Hbf', lat: 53.55285, lon: 10.00716 },
    atD: '2026-12-26',
    atHm: '23:08',
    atCat: 'nahsh'
  };
  const context = vm.createContext({
    Date: MockDate,
    viewOf: () => view,
    isDB: () => false,
    isRS: () => false,
    depAtAnchorMs: () => absMs,
    nahshLocFor: async () => 'hamburg',
    nahshBoardEntries: async () => [{
      tripId: 're70', line: 'RE70', direction: 'Kiel Hbf', trainNumber: '011238',
      plannedTime: '23:08', actualTime: '23:08', hasRT: true, absMs, plat: '7G-I'
    }],
    packDfrEntries: async () => { throw new Error('Unexpected delfirouting fallback'); },
    renderPanels: () => {}
  });
  vm.runInContext(sourceBetween('async function fetchAtDeps(', '// Auswahl setzen'), context);
  await context.fetchAtDeps('Hamburg');
  assert.equal(view.atDeps.length, 1);
  assert.equal(view.atDeps[0].trainNumber, '011238');
  assert.equal(view.atDeps[0].line, 'RE70');
});

function createRenderContext() {
  const context = vm.createContext({
    Date: MockDate,
    depFilterOk: () => true,
    escapeHtml: value => String(value),
    rowFollowHTML: () => '',
    isDB: () => false,
    cdSpan: () => '<span class="cd">0:31</span>',
    WALK_SPEED_KMH: 5,
    CD_MAX_S: 180
  });
  vm.runInContext(sourceBetween('function dfrRailLabel(', 'function rtJnyHTML('), context);
  vm.runInContext(sourceBetween('function depWindow(', 'function earlierHTML('), context);
  vm.runInContext(sourceBetween('function liveDepartureTargetMs(', 'function tripCountdownTargetMs('), context);
  vm.runInContext(sourceBetween('function busLinesHTML(', '// ---------- Folgefahrten'), context);
  return context;
}

function departure(line, trainNumber, minute = 8) {
  const absMs = new RealDate(2026, 11, 26, 23, minute, 0).getTime();
  return {
    tripId: `trip-${line}`,
    line,
    trainNumber,
    direction: 'Kiel Hbf',
    plannedTime: `23:${String(minute).padStart(2, '0')}`,
    actualTime: `23:${String(minute).padStart(2, '0')}`,
    status: 'PREDICTED',
    actualRelativeTime: (absMs - fixedMs) / 1000,
    absMs,
    plat: '7G-I',
    alerts: []
  };
}

test('renders a blue train number and a two-line rail row', () => {
  const context = createRenderContext();
  const view = {
    stop: { shortName: 'Hamburg' },
    meters: 0,
    fetchTs: fixedMs,
    deps: [departure('RE70', '011238')],
    platforms: {}
  };
  const lines = context.busLinesHTML(view, null, false);
  assert.equal(lines.length, 1);
  assert.match(lines[0].html, /class="bl soon israil"/);
  assert.match(lines[0].html, /RE70/);
  assert.match(lines[0].html, /<span class="dfrtn"> · Zug-Nr\. 11238<\/span>/);
  assert.match(lines[0].html, /23:08/);
  assert.match(html, /\.bl\.israil \{ flex-wrap: wrap; row-gap: 0; \}/);
  assert.match(html, /\.bl\.israil \.dfrtn \{ color: #7dd3fc; font-weight: 700; font-size: 0\.8rem; \}/);
  assert.match(html, /\.bl\.israil \.btime \{ flex: 0 0 100%; text-align: left; \}/);
});

test('keeps bus rows single-line and does not display internal bus codes', () => {
  const context = createRenderContext();
  const view = {
    stop: { shortName: 'Kiel' },
    meters: 0,
    fetchTs: fixedMs,
    deps: [departure('743', '3743802')],
    platforms: {}
  };
  const lines = context.busLinesHTML(view, null, false);
  assert.equal(lines.length, 1);
  assert.doesNotMatch(lines[0].html, /israil|Zug-Nr\.|3743802/);
  assert.doesNotMatch(html, /\.bl:not\(\.israil\)[^{]*\{[^}]*flex-wrap: wrap/);
});
