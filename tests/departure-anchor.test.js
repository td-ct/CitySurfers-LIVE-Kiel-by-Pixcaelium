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
const fixedMs = new RealDate(2026, 11, 26, 22, 41, 0).getTime();
class MockDate extends RealDate {
  constructor(...args) {
    super(...(args.length ? args : [fixedMs]));
  }
  static now() {
    return fixedMs;
  }
}

function departure(hour, minute, line) {
  const absMs = new RealDate(2026, 11, 26, hour, minute, 0).getTime();
  return {
    tripId: `trip-${hour}-${minute}`,
    line,
    direction: 'Testziel',
    plannedTime: `${String(hour).padStart(2, '0')}:${String(minute).padStart(2, '0')}`,
    actualTime: `${String(hour).padStart(2, '0')}:${String(minute).padStart(2, '0')}`,
    status: 'PLANNED',
    actualRelativeTime: (absMs - fixedMs) / 1000,
    absMs,
    alerts: []
  };
}

function createContext() {
  const past = departure(18, 4, 'S3');
  const future = departure(23, 0, 'RE7');
  const view = {
    stop: { shortName: 'Mannheim', name: 'Mannheim Hauptbahnhof' },
    meters: 0,
    fetchTs: fixedMs,
    deps: null,
    platforms: null,
    fetched: false,
    atHm: '18:00',
    atD: '2026-12-26',
    atDeps: [past, future],
    atLoading: false,
    atErr: null,
    atTs: fixedMs,
    atSrc: 'delfirouting'
  };
  let rendered = '';
  const context = vm.createContext({
    Date: MockDate,
    currentStop: { shortName: 'Mannheim', name: 'Mannheim Hauptbahnhof' },
    currentBus: null,
    stopViews: new Map([['Mannheim', view]]),
    stationPanel: { hidden: true, innerHTML: '' },
    stationPanelOpen: true,
    stationPanelCache: '',
    stationPanelSetHTML: inner => { rendered = inner; },
    isRS: () => false,
    isDB: () => false,
    remoteStops: new Map(),
    RS_SVC_LABEL: {},
    escapeHtml: value => String(value),
    starHTML: () => '',
    tabGpsBtnHTML: () => '',
    PACK_SRCS: [],
    depAtLabel: () => '26.12.26 18:00 Uhr',
    fetchAtDeps: () => { throw new Error('Unexpected refetch'); },
    depFilterOk: () => true,
    dfrRailLabel: () => false,
    dfrServiceNumbersHTML: () => '',
    rowFollowHTML: () => '',
    cdSpan: () => '',
    WALK_SPEED_KMH: 5,
    CD_MAX_S: 180,
    walkOrigin: () => null,
    walkMeters: async () => null,
    nearbyAnchorMs: () => 0,
    nearbyPanelHTML: () => '',
    fetchNearbyDeps: () => {}
  });
  vm.runInContext(sourceBetween('function depWindow(', 'function earlierHTML('), context);
  vm.runInContext(sourceBetween('function liveDepartureTargetMs(', 'function tripCountdownTargetMs('), context);
  vm.runInContext(sourceBetween('function busLinesHTML(', '// ---------- Folgefahrten'), context);
  vm.runInContext(sourceBetween('function renderStationPanel()', '// Kopf eines umschaltbaren Blocks'), context);
  return { context, view, past, future, rendered: () => rendered };
}

test('renders past departures for an explicitly selected date and time', () => {
  const { context, rendered } = createContext();
  context.renderStationPanel();
  assert.match(rendered(), /Abfahrten ab 26\.12\.26 18:00 Uhr/);
  assert.match(rendered(), /18:04/);
  assert.match(rendered(), /S3/);
  assert.match(rendered(), /23:00/);
  assert.match(rendered(), /RE7/);
});

test('keeps the normal live view filtered to recent and future departures', () => {
  const { context, view, past, future } = createContext();
  const liveView = {
    stop: view.stop,
    meters: 0,
    fetchTs: fixedMs,
    deps: [past, future],
    platforms: null
  };
  const lines = context.busLinesHTML(liveView, null, false);
  assert.equal(lines.length, 1);
  assert.match(lines[0].html, /23:00/);
  assert.doesNotMatch(lines[0].html, /18:04/);
});

test('keeps recently departed live entries visible for three minutes', () => {
  const { context, view } = createContext();
  const recent = departure(22, 40, 'S2');
  const liveView = {
    stop: view.stop,
    meters: 0,
    fetchTs: fixedMs,
    deps: [recent],
    platforms: null
  };
  const lines = context.busLinesHTML(liveView, null, false);
  assert.equal(lines.length, 1);
  assert.match(lines[0].html, /22:40/);
  assert.match(lines[0].html, /abgefahren/);
});

test('renders the nearby option once while the station panel is frozen', () => {
  const { context, rendered } = createContext();
  context.stationPanelOpen = false;
  context.stationPanelCache = 'CACHED';
  let calls = 0;
  context.nearbyPanelHTML = () => { calls++; return 'NEARBY'; };
  context.renderStationPanel();
  assert.equal(calls, 1);
  assert.match(rendered(), /CACHEDNEARBY/);
  assert.doesNotMatch(rendered(), /NEARBYNEARBY/);
});
