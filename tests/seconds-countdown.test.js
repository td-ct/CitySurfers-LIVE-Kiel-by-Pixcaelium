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
const fixedMs = new RealDate(2026, 11, 27, 12, 0, 0).getTime();
class MockDate extends RealDate {
  constructor(...args) {
    super(...(args.length ? args : [fixedMs]));
  }
  static now() {
    return fixedMs;
  }
}

function hhmmToMin(value) {
  const match = /^(\d{1,2}):(\d{2})$/.exec(String(value || ''));
  return match ? Number(match[1]) * 60 + Number(match[2]) : null;
}

function clockMs(value) {
  const minutes = hhmmToMin(value);
  if (minutes == null) return null;
  return new RealDate(2026, 11, 27, 0, minutes).getTime();
}

function baseContext(extra = {}) {
  const context = vm.createContext({
    Date: MockDate,
    CD_MAX_S: 180,
    SZT_TAKEOVER_S: 30,
    isDB: () => false,
    hhmmAbsMs: clockMs,
    hhmmToMin,
    escapeHtml: value => String(value).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])),
    ...extra
  });
  vm.runInContext(sourceBetween('function cdFmt(', 'function liveDepartureTargetMs('), context);
  vm.runInContext(sourceBetween('function liveDepartureTargetMs(', '// 1-Sekunden-Ticker'), context);
  vm.runInContext(sourceBetween('function tripCdHTML(', 'function busLinesHTML('), context);
  vm.runInContext(sourceBetween('function routeCdChipHTML(', '// (v1.6.5: Der Raum-Zeit-Chip'), context);
  return context;
}

test('uses seconds only for eligible live departure targets', () => {
  const context = baseContext();
  const view = { fetchTs: fixedMs, stop: { shortName: 'KVG:1' } };
  assert.equal(context.liveDepartureTargetMs(view, { status: 'PREDICTED', actualRelativeTime: 12.5 }), fixedMs + 12500);
  assert.equal(context.liveDepartureTargetMs(view, { status: 'STOPPING', actualRelativeTime: 8 }), fixedMs + 8000);
  assert.equal(context.liveDepartureTargetMs(view, { status: 'PLANNED', actualRelativeTime: 12 }), null);
  assert.equal(context.liveDepartureTargetMs(view, { status: 'PREDICTED', actualRelativeTime: 12, planned: true }), null);
  assert.equal(context.liveDepartureTargetMs(view, { status: 'PREDICTED', actualRelativeTime: 12, earlier: true }), null);
  assert.equal(context.liveDepartureTargetMs(view, { status: 'PREDICTED' }), null);
  assert.equal(context.liveDepartureTargetMs(view, { status: 'PREDICTED', actualRelativeTime: NaN }), null);
  assert.equal(context.liveDepartureTargetMs(null, { status: 'PREDICTED', actualRelativeTime: 12 }), null);
  const dbContext = baseContext({ isDB: () => true });
  assert.equal(dbContext.liveDepartureTargetMs(view, { status: 'PREDICTED', actualRelativeTime: 12 }), null);
});

test('prioritizes GPS ETA and live board targets over minute values', () => {
  const context = baseContext();
  const etaMs = fixedMs + 5000;
  const liveMs = fixedMs + 10000;
  assert.equal(context.tripCountdownTargetMs('12:01', '12:02', etaMs, liveMs), etaMs);
  assert.equal(context.tripCountdownTargetMs('12:01', '12:02', null, liveMs), liveMs);
  assert.equal(context.tripCountdownTargetMs('12:01', '12:02', null, null), clockMs('12:01'));
  assert.equal(context.tripCountdownTargetMs('', '12:02', null, null), clockMs('12:02'));
});

test('keeps the existing 180 second countdown threshold', () => {
  const context = baseContext();
  assert.match(context.tripCdHTML(fixedMs, fixedMs + 180000, null), /data-cd=/);
  assert.equal(context.tripCdHTML(fixedMs, fixedMs + 180001, null), '');
  assert.equal(context.tripCdHTML(fixedMs, fixedMs + 900, null), '');
  assert.match(context.tripCdHTML(fixedMs, fixedMs + 901, null), /data-cd=/);
  assert.match(context.routeCdChipHTML(fixedMs + 180000), /data-cd=/);
  const beyond = context.routeCdChipHTML(fixedMs + 180001);
  assert.doesNotMatch(beyond, /data-cd=/);
  assert.match(beyond, /3 min/);
});

test('renders departure and arrival countdowns in journey result legs', () => {
  const context = baseContext({
    rtStopNameHTML: value => String(value),
    rtDelaySpan: () => '',
    dfrServiceNumbersHTML: () => ''
  });
  vm.runInContext(sourceBetween('function rtJnyHTML(', 'function rtTimeCols('), context);
  const rendered = context.rtJnyHTML({ from: 'Start', to: 'Ziel', dep: '12:01', arr: '12:02', line: '50', dir: 'Richtung' });
  assert.equal((rendered.match(/data-cd=/g) || []).length, 2);
  assert.match(rendered, new RegExp('los in <span class="cd" data-cd="' + clockMs('12:01') + '"'));
  assert.match(rendered, new RegExp('da in <span class="cd" data-cd="' + clockMs('12:02') + '"'));
});

test('renders an arrival countdown at an intermediate route leg', () => {
  const context = baseContext({
    sztSecWatch: () => null,
    rtTimeCols: (sec, isDep) => ({ gep: isDep ? sec.dep : sec.arr, akt: '', delay: '' }),
    dfrServiceNumbersHTML: () => '',
    bikeSecBtnHTML: () => ''
  });
  vm.runInContext(sourceBetween('function rtLegSecHTML(', 'function routeStartEff('), context);
  const sec = { from: 'Start', to: 'Umstieg', dep: '12:01', arr: '12:02', line: '50', dir: 'Richtung' };
  const rendered = context.rtLegSecHTML(
    { secOpen: [false, false] },
    { depAbsMs: clockMs('12:01'), arrAbsMs: clockMs('12:10') },
    sec,
    1,
    false,
    '',
    '',
    ''
  );
  assert.equal((rendered.match(/data-cd=/g) || []).length, 2);
  assert.match(rendered, new RegExp('da in <span class="cd" data-cd="' + clockMs('12:02') + '"'));
  assert.doesNotMatch(rendered, new RegExp('data-cd="' + clockMs('12:10') + '"'));
});

test('renders live targets and countdowns in expanded route stop rows', () => {
  const context = baseContext({
    livePos: () => null,
    sztSecWatch: () => null,
    routeTFFillLast: {},
    routeStopMatch: () => null,
    secFollowHTML: () => '',
    sztExitHTML: () => ''
  });
  vm.runInContext(sourceBetween('function routeSecStopsHTML(', 'function routeNowStr('), context);
  const base = { name: 'Base', dS: '12:01', dR: '12:01', aS: '12:01', aR: '12:01' };
  const sec = {
    from: 'Base',
    to: 'Base',
    stops: [base],
    ext: true,
    extStops: [
      { name: 'Before', dS: '11:59', dR: '11:59' },
      base,
      { name: 'After', dS: '12:02', dR: '12:01' }
    ],
    extFrom: 1,
    extTo: 1
  };
  const rendered = context.routeSecStopsHTML({ con: { secs: [sec] }, prog: [-1], trail: [], at: [], mark: {} }, 0);
  const rows = rendered.split('<div class="trow').slice(1);
  const before = rows.find(row => row.includes('Before'));
  const after = rows.find(row => row.includes('After'));
  assert.doesNotMatch(before, /data-cd=/);
  assert.match(after, /<span class="takt">12:01<\/span>/);
  assert.match(after, /<span class="tdelay down">-1m<\/span>/);
  assert.match(after, new RegExp('data-cd="' + clockMs('12:01') + '"'));
  assert.equal((rendered.match(/data-cd=/g) || []).length, 2);
});

test('uses the live board target at the current GPS stop without an ETA', () => {
  const currentTrip = {
    tripId: 'trip',
    sn: 'stop',
    route: '50',
    direction: 'Richtung',
    stops: [{ key: 'stop|trip', shortName: 'stop', name: 'Halt', plannedTime: '12:00', time: '' }],
    delay: {},
    progressIdx: -1,
    atIdx: null,
    mark: null,
    fromIdx: 0,
    expand: false
  };
  const boardView = {
    stop: { shortName: 'stop' },
    fetchTs: fixedMs,
    deps: [{ tripId: 'trip', status: 'PREDICTED', actualRelativeTime: 10, planned: false }]
  };
  const context = baseContext({
    currentTrip,
    currentBus: { tripId: 'trip' },
    stopViews: new Map([['stop', boardView]]),
    tripBeamLast: { show: false },
    livePos: () => ({ lat: 54.3, lon: 10.1 }),
    sztTripWatch: () => null,
    sztFresh: () => null,
    tripProgressUpdate: () => ({ atIdx: 0 }),
    notifyTripProgress: () => {},
    stops: [{ shortName: 'stop' }],
    ringing: new Set(),
    firedAlarms: new Set(),
    alarms: new Set(),
    bikeBtnHTML: () => '',
    tripFollowHTML: () => '',
    sztTripHeadHTML: () => '',
    gpsState: 'on',
    sztRowEta: () => null,
    sztExitHTML: () => ''
  });
  vm.runInContext(sourceBetween('function tripSectionHTML(', '// ---------- Kontinuierlicher GPS-Fortschritt'), context);
  const rendered = context.tripSectionHTML();
  assert.match(rendered, new RegExp('data-cd="' + (fixedMs + 10000) + '"'));
  assert.match(rendered, new RegExp('>in <span class="cd" data-cd="' + (fixedMs + 10000) + '">0:10<\\/span>'));
});
