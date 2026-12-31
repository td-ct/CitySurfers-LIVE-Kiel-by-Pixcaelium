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
const fixedMs = new RealDate(2026, 11, 31, 13, 30, 0).getTime();
class MockDate extends RealDate {
  constructor(...args) {
    super(...(args.length ? args : [fixedMs]));
  }
  static now() {
    return fixedMs;
  }
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

function row(overrides = {}) {
  const tripId = overrides.tripId || 'trip-1';
  return {
    sn: 'stop-1',
    name: 'Kiel An der Au',
    footM: 100,
    tripId,
    line: '22',
    direction: 'Ziel ' + tripId,
    absMs: fixedMs + 10 * 60000,
    plannedTime: '13:40',
    actualTime: '13:40',
    status: 'PLANNED',
    planned: true,
    live: false,
    page: 'later',
    ...overrides
  };
}

function createContext() {
  const context = vm.createContext({
    Date: MockDate,
    WALK_SPEED_KMH: 5,
    CD_MAX_S: 180,
    listMode: 'flat',
    flatBusy: false,
    flatReach: [],
    flatBaseRows: [],
    flatEarlierRows: [],
    flatLaterRows: [],
    flatEarlierExhausted: false,
    flatLaterExhausted: false,
    flatPageLoading: '',
    flatError: '',
    flatHasCd: false,
    sugBox: { scrollTop: 0, innerHTML: '', hidden: false },
    depFilterOk: () => true,
    isDB: () => false,
    isRS: () => false,
    cdSpan: ms => '<span class="cd" data-cd="' + ms + '">0:55</span>',
    escapeHtml,
    dfrServiceNumbersHTML: () => '',
    formatDist: value => Math.round(value) + ' m',
    remoteStops: new Map(),
    dbStopOf: () => null,
    nahshLocFor: async () => 'local-lid'
  });
  vm.runInContext(sourceBetween('function flatDayKey(', 'function flatWalkSec('), context);
  vm.runInContext(sourceBetween('function flatWalkSec(', 'const listModeBtn = document.getElementById("listModeBtn");'), context);
  vm.runInContext(sourceBetween('async function flatBoardPageRows(', '// Flachmodus: Abfahrten laufend frisch halten'), context);
  return context;
}

test('renders two readable lines without truncating direction or station', () => {
  const context = createContext();
  const direction = 'Ein sehr langer Fahrtrichtungstext der vollständig lesbar bleiben soll';
  const station = 'Kiel Haltestelle mit einem ebenfalls sehr langen vollständigen Namen';
  const html = context.flatRowHTML(row({
    direction,
    name: station,
    absMs: fixedMs + 55000,
    plannedTime: '13:30',
    status: 'PREDICTED',
    planned: false,
    live: true,
    page: ''
  }), fixedMs);
  assert.equal((html.match(/class="flatline /g) || []).length, 2);
  assert.ok(html.includes(direction));
  assert.ok(html.includes(station));
  assert.match(html, /data-cd="/);
  assert.doesNotMatch(html, /mqwrap|mqi|text-overflow/);
});

test('escapes row content and withholds seconds from board and planned values', () => {
  const context = createContext();
  const board = context.flatRowHTML(row({
    direction: '<b>Ziel</b>',
    absMs: fixedMs + 55000,
    status: 'PREDICTED',
    planned: false,
    live: false
  }), fixedMs);
  assert.ok(board.includes('&lt;b&gt;Ziel&lt;/b&gt;'));
  assert.doesNotMatch(board, /<b>Ziel<\/b>/);
  assert.doesNotMatch(board, /data-cd=/);
  assert.match(board, /los in/);
  const planned = context.flatRowHTML(row({ planned: true }), fixedMs);
  assert.match(planned, /geplant/);
  assert.doesNotMatch(planned, /data-cd=/);
});

test('deduplicates by trip and connection using the shortest walk and preserves different days', () => {
  const context = createContext();
  const shared = { line: '22', direction: 'Gemeinsames Ziel' };
  const near = row({ ...shared, tripId: 'same', sn: 'near', footM: 300, absMs: fixedMs + 10 * 60000, plannedTime: '13:40' });
  const far = row({ ...shared, tripId: 'same', sn: 'far', footM: 100, absMs: fixedMs + 12 * 60000, plannedTime: '13:42' });
  const alias = row({ ...shared, tripId: 'hafas', sn: 'alias', footM: 50, absMs: fixedMs + 12 * 60000, plannedTime: '13:42' });
  const nextDay = row({ ...shared, tripId: 'next', sn: 'next-day', footM: 20, absMs: fixedMs + 86400000 + 12 * 60000, plannedTime: '13:42' });
  const result = context.flatDedupRows([near, far, alias, nextDay]);
  assert.equal(result.length, 2);
  assert.deepEqual(Array.from(result, r => r.sn).sort(), ['alias', 'next-day']);
});

test('selects at most six fresh rows in the requested time direction', () => {
  const context = createContext();
  const existing = [row({ tripId: 'existing', direction: 'Bestehend' })];
  const candidates = Array.from({ length: 8 }, (_, i) => row({
    tripId: 'candidate-' + i,
    direction: 'Kandidat ' + i,
    absMs: fixedMs + (i + 1) * 60000,
    plannedTime: '14:' + String(i).padStart(2, '0')
  }));
  candidates.push(row({ tripId: 'existing', direction: 'Duplikat', absMs: fixedMs + 20 * 60000 }));
  const later = context.flatFreshRows(candidates, existing, 'later');
  const earlier = context.flatFreshRows(candidates, existing, 'earlier');
  assert.equal(later.length, 6);
  assert.equal(earlier.length, 6);
  assert.equal(later[0].tripId, 'candidate-0');
  assert.equal(earlier[0].tripId, 'candidate-7');
  assert.ok(later.every((r, i) => i === 0 || later[i - 1].absMs <= r.absMs));
  assert.ok(earlier.every((r, i) => i === 0 || earlier[i - 1].absMs >= r.absMs));
});

test('treats the same trip id on another day as a fresh connection', () => {
  const context = createContext();
  const existing = [row({ tripId: 'same', direction: 'Gleich', absMs: fixedMs, plannedTime: '13:30' })];
  const candidate = row({ tripId: 'same', direction: 'Gleich', absMs: fixedMs + 86400000, plannedTime: '13:30' });
  assert.equal(context.flatFreshRows([candidate], existing, 'later').length, 1);
});

test('keeps explicitly loaded earlier rows and hides stale unpaged rows', () => {
  const context = createContext();
  context.flatBaseRows = [
    row({ tripId: 'old', absMs: fixedMs - 10 * 60000, page: '' }),
    row({ tripId: 'future', absMs: fixedMs + 10 * 60000, page: '' })
  ];
  context.flatEarlierRows = [row({ tripId: 'earlier', absMs: fixedMs - 60 * 60000, page: 'earlier' })];
  context.flatLaterRows = [row({ tripId: 'later', absMs: fixedMs + 60 * 60000, page: 'later' })];
  const visible = context.flatVisibleRows(fixedMs);
  assert.deepEqual(Array.from(visible, r => r.tripId).sort(), ['earlier', 'future', 'later']);
});

test('places earlier above and later below the two-line results', () => {
  const context = createContext();
  context.flatBaseRows = [row({ tripId: 'visible', page: '', absMs: fixedMs + 10 * 60000 })];
  context.flatRender();
  const rendered = context.sugBox.innerHTML;
  const earlier = rendered.indexOf('data-flatpage="earlier"');
  const item = rendered.indexOf('class="flatitem');
  const later = rendered.indexOf('data-flatpage="later"');
  assert.ok(earlier >= 0 && earlier < item && item < later);
  assert.equal((rendered.match(/class="flatline /g) || []).length, 2);
  context.flatPageLoading = 'earlier';
  context.flatRender();
  assert.match(context.sugBox.innerHTML, /data-flatpage="earlier" disabled/);
  context.flatEarlierExhausted = true;
  context.flatRender();
  assert.doesNotMatch(context.sugBox.innerHTML, /data-flatpage="earlier"/);
});

test('loads board pages with the correct station masks and without live second flags', async () => {
  const context = createContext();
  context.flatReach = [
    { s: { shortName: 'local', name: 'Lokal' }, footM: 100 },
    { s: { shortName: 'DB:1', name: 'Bahnhof' }, footM: 200 }
  ];
  context.isDB = sn => sn.startsWith('DB:');
  context.dbStopOf = () => ({ lid: 'db-lid' });
  const calls = [];
  context.nahshBoardEntries = async (lid, date, mask) => {
    calls.push({ lid, date: date.getTime(), mask });
    return [
      { tripId: lid + '-old', line: '22', direction: 'Alt', absMs: fixedMs - 60000, plannedTime: '13:29', actualTime: '13:29', hasRT: false },
      { tripId: lid + '-new', line: '22', direction: 'Neu', absMs: fixedMs + 60000, plannedTime: '13:31', actualTime: '13:31', hasRT: false }
    ];
  };
  const result = await context.flatBoardPageRows(fixedMs, 'later', fixedMs);
  assert.equal(result.ok, true);
  assert.equal(result.error, '');
  assert.deepEqual(calls.map(c => c.mask).sort(), ['31', '32']);
  assert.equal(result.rows.length, 2);
  assert.ok(result.rows.every(r => r.live === false && r.planned === true && r.hafas === true && r.page === 'later'));
});

test('appends six earlier and later connections at the current boundaries', async () => {
  for (const direction of ['earlier', 'later']) {
    const context = createContext();
    const base = row({ tripId: 'base-' + direction, direction: 'Basis', absMs: fixedMs + 30 * 60000, page: '' });
    context.flatReach = [{ s: { shortName: 'local', name: 'Lokal' }, footM: 100 }];
    context.flatBaseRows = [base];
    const calls = [];
    context.flatBoardPageRows = async (anchorMs, dir, boundaryMs) => {
      calls.push({ anchorMs, dir, boundaryMs });
      const rows = Array.from({ length: 6 }, (_, i) => row({
        tripId: dir + '-' + i,
        direction: dir + ' ' + i,
        absMs: boundaryMs + (dir === 'earlier' ? -(i + 1) : i + 1) * 60000,
        page: dir
      }));
      return { rows, ok: true, error: '' };
    };
    await context.flatPage(direction);
    assert.equal(calls.length, 1);
    assert.equal(calls[0].boundaryMs, base.absMs);
    assert.equal(calls[0].anchorMs, base.absMs + (direction === 'earlier' ? -3 : 1) * 60000);
    const target = direction === 'earlier' ? context.flatEarlierRows : context.flatLaterRows;
    assert.equal(target.length, 6);
    assert.equal(context.flatBusy, false);
    assert.match(context.sugBox.innerHTML, new RegExp(direction + ' 0'));
  }
});

test('routes a paged HAFAS trip through JourneyDetails when opened', async () => {
  const context = createContext();
  vm.runInContext(sourceBetween('function findDepOf(', 'async function selectTrip('), context);
  vm.runInContext(sourceBetween('async function selectTrip(', '// (Soll-Zeiten je Station'), context);
  const departure = row({ tripId: 'hafas-1', hafas: true, planned: false, plannedTime: '13:40' });
  context.flatLaterRows = [departure];
  context.viewOf = () => ({ deps: [], planned: [], earlier: [] });
  context.currentTrip = null;
  context.currentBus = { tripId: 'hafas-1', tripOpen: false, trip: null };
  context.tripDelayCache = new Map();
  context.tripBeamGeo = null;
  context.renderBusPanel = () => {};
  context.tripTitleSync = () => {};
  const calls = [];
  context.dbTrip = async (...args) => { calls.push(args); };
  context.apiFetch = async () => { throw new Error('KVG live path must not be used'); };
  assert.equal(context.findDepOf('stop-1', 'hafas-1'), departure);
  await context.selectTrip('stop-1', 'hafas-1');
  assert.deepEqual(calls, [['hafas-1', '13:40', true]]);
  assert.equal(context.currentBus.tripOpen, true);
});

test('preserves paged rows during an automatic flat list refresh', async () => {
  const context = createContext();
  vm.runInContext(sourceBetween('async function buildFlatList() {', 'async function flatBoardPageRows('), context);
  const earlier = row({ tripId: 'earlier', direction: 'Früher', absMs: fixedMs - 60 * 60000, page: 'earlier' });
  const later = row({ tripId: 'later', direction: 'Später', absMs: fixedMs + 60 * 60000, page: 'later' });
  context.flatContextKey = '54.355,10.071|std';
  context.flatBaseRows = [row({ tripId: 'old-base', direction: 'Alt', page: '' })];
  context.flatEarlierRows = [earlier];
  context.flatLaterRows = [later];
  context.listPos = () => ({ lat: 54.35518, lon: 10.07141 });
  context.sugFilter = { mm: false };
  context.stops = [{ shortName: 'local', name: 'Lokal', lat: 54.35522, lon: 10.07167 }];
  context.dist = () => 0;
  context.FLAT_AIR_FACTOR = 1.3;
  context.FLAT_WALK_MAX_MIN = 15;
  context.FLAT_MAX_STOPS = 20;
  context.FLAT_DEP_MAX_MIN = 30;
  context.sugTypeAllowed = () => true;
  context.FOOT_TABLE = 'https://osrm.invalid';
  context.apiFetch = async () => ({ ok: true, json: async () => ({ distances: [[0, 100]] }) });
  context.depCache = new Map();
  context.getDepartures = async () => [{
    tripId: 'new-base', line: '22', direction: 'Neue Basis', actualRelativeTime: 600,
    plannedTime: '13:40', actualTime: '13:40', status: 'PLANNED'
  }];
  context.loadPlatforms = async () => ({});
  await context.buildFlatList();
  assert.equal(context.flatBaseRows.length, 1);
  assert.equal(context.flatBaseRows[0].tripId, 'new-base');
  assert.deepEqual(context.flatEarlierRows, [earlier]);
  assert.deepEqual(context.flatLaterRows, [later]);
  assert.match(context.sugBox.innerHTML, /Früher/);
  assert.match(context.sugBox.innerHTML, /Später/);
  assert.match(context.sugBox.innerHTML, /Neue Basis/);
});

test('keeps paging retryable after a board error', async () => {
  const context = createContext();
  context.flatReach = [{ s: { shortName: 'local', name: 'Lokal' }, footM: 100 }];
  context.flatBaseRows = [row({ tripId: 'base', page: '' })];
  context.flatBoardPageRows = async () => ({ rows: [], ok: false, error: 'network' });
  await context.flatPage('later');
  assert.equal(context.flatLaterExhausted, false);
  assert.match(context.flatError, /erneut versuchen/);
  assert.match(context.sugBox.innerHTML, /data-flatpage="later"/);
});
