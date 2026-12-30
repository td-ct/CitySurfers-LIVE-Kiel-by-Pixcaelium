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

function transferContext() {
  const context = vm.createContext({});
  vm.runInContext(sourceBetween('function hhmmToMin(', 'function expectedPlannedMin('), context);
  vm.runInContext(sourceBetween('const ROUTE_MIN_TRANSFER_MIN', 'function routeWalkMOf('), context);
  return context;
}

function leg(line, dep, arr, tid) {
  return { kind: 'jny', line, dep, arr, depP: dep, arrP: arr, tid };
}

function connection(secs) {
  return { secs };
}

test('rejects the reproduced zero minute transfer and enforces two minutes', () => {
  const context = transferContext();
  const screenshot = connection([
    leg('22', '19:29', '19:34', 3351468),
    leg('81', '19:34', '19:45', 3345553)
  ]);
  assert.equal(context.routeTransferOk(screenshot), false);
  const oneMinute = connection([
    leg('22', '19:29', '19:34', 3351468),
    leg('81', '19:35', '19:45', 3345553)
  ]);
  assert.equal(context.routeTransferOk(oneMinute), false);
  const twoMinutes = connection([
    leg('22', '19:29', '19:34', 3351468),
    leg('81', '19:36', '19:45', 3345553)
  ]);
  assert.equal(context.routeTransferOk(twoMinutes), true);
});

test('allows same vehicle continuing and a two minute midnight transfer', () => {
  const context = transferContext();
  const sameVehicle = connection([
    leg('81', '23:50', '23:59', 3345553),
    leg('81', '23:59', '00:20', 3345553)
  ]);
  assert.equal(context.routeTransferOk(sameVehicle), true);
  const midnight = connection([
    leg('22', '23:40', '23:59', 3351468),
    leg('81', '00:01', '00:20', 3345553)
  ]);
  assert.equal(context.routeTransferOk(midnight), true);
  const tooEarly = connection([
    leg('22', '23:40', '23:59', 3351468),
    leg('81', '00:00', '00:20', 3345553)
  ]);
  assert.equal(context.routeTransferOk(tooEarly), false);
});

test('initial search continues past an invalid page and returns later valid connections', async () => {
  const context = transferContext();
  const invalid = Object.assign(connection([
    leg('22', '19:29', '19:34', 3351468),
    leg('81', '19:34', '19:45', 3345553)
  ]), { id: 'invalid', depAbsMs: Date.now() + 3600000, depAbsMsP: Date.now() + 3600000 });
  const valid = Object.assign(connection([
    leg('42', '19:48', '20:04', 3349008),
    leg('13', '20:13', '20:18', 3352545)
  ]), { id: 'valid', depAbsMs: Date.now() + 7200000, depAbsMsP: Date.now() + 7200000 });
  const calls = [];
  const rtRef = { searching: null, cons: [], err: null, loading: false, searched: false, altAuto: false };
  const savedTime = '2026-12-30T19:25';
  Object.assign(context, {
    routeActiveTab: 0,
    routeTabs: [rtRef],
    routeSearchSeq: 0,
    routeNowMode: false,
    routeSel: { time: savedTime, start: {}, dest: {}, backend: 'droute' },
    routeShowMissed: false,
    routePastSeenMs: null,
    routePastJumpMin: 10,
    gpsState: 'off',
    myPos: null,
    routeLoading: false,
    routeSearchErr: null,
    routeCons: [],
    routeArr: false,
    ROUTE_CONS_SHOW: 6,
    renderRoutePanel: () => {},
    routeCoordsOf: () => null,
    routeZubringerFix: value => value,
    routeMobWalkUpgrade: value => value,
    routeMobFeetTrim: value => value,
    routeNearStopSynth: async value => value,
    routeAwayGoalDrop: value => value,
    routeDirectApply: async value => value,
    routeApplySort: value => value,
    routeDiversify: value => value,
    routeSig: value => value.id,
    routeTripSearch: async () => {
      calls.push(context.routeSel.time);
      return [calls.length === 1 ? invalid : valid];
    },
    routeUpdateChosen: () => {},
    openRouteCon: () => {}
  });
  vm.runInContext(sourceBetween('async function routeRunSearch(', 'async function routeMoreCons('), context);
  await context.routeRunSearch();
  assert.equal(calls.length, 3);
  assert.deepEqual(Array.from(context.routeCons, value => value.id), ['valid']);
  assert.deepEqual(Array.from(rtRef.cons, value => value.id), ['valid']);
  assert.equal(context.routeSel.time, savedTime);
  assert.equal(context.routeLoading, false);
});

test('filters invalid transfers in initial search and paging', () => {
  const context = transferContext();
  const invalid = connection([
    leg('22', '19:29', '19:34', 3351468),
    leg('81', '19:34', '19:45', 3345553)
  ]);
  const valid = connection([
    leg('42', '19:48', '20:04', 3349008),
    leg('13', '20:13', '20:18', 3352545)
  ]);
  assert.deepEqual(Array.from(context.routeFilterTransfers([invalid, valid])), [valid]);
  const initial = sourceBetween('async function routeRunSearch(', 'async function routeMoreCons(');
  const paging = sourceBetween('async function routeMoreCons(', 'function routeUpdateChosen(');
  assert.equal((initial.match(/cons = routeFilterTransfers\(cons\);/g) || []).length, 1);
  assert.equal((paging.match(/cons = routeFilterTransfers\(cons\);/g) || []).length, 1);
});
