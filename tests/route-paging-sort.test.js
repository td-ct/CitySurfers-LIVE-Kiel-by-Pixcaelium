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
const baseMs = new RealDate(2026, 11, 30, 12, 0, 0).getTime();

function hhmmToMin(value) {
  const match = /^(\d{1,2}):(\d{2})$/.exec(String(value || ''));
  return match ? Number(match[1]) * 60 + Number(match[2]) : null;
}

function hhmm(minutes) {
  return String(Math.floor(minutes / 60)).padStart(2, '0') + ':' + String(minutes % 60).padStart(2, '0');
}

function formatMs(ms) {
  const d = new RealDate(ms);
  const p = value => String(value).padStart(2, '0');
  return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate()) + 'T' + p(d.getHours()) + ':' + p(d.getMinutes());
}

function connection(id, depMin, arrMin = depMin + 30) {
  const depAbsMs = baseMs + depMin * 60000;
  return {
    id,
    dep: hhmm(depMin),
    depP: hhmm(depMin),
    arr: hhmm(arrMin),
    arrP: hhmm(arrMin),
    depAbsMs,
    depAbsMsP: depAbsMs,
    arrAbsMs: baseMs + arrMin * 60000,
    depMin,
    arrMin,
    dur: arrMin - depMin,
    chg: 0,
    secs: [{ kind: 'jny', line: id, dep: hhmm(depMin), arr: hhmm(arrMin) }]
  };
}

function sortContext() {
  const context = vm.createContext({
    routeSort: 'dep',
    routeRain: false,
    hhmmToMin
  });
  vm.runInContext(sourceBetween('function routeArrMin(', 'function routeSortBtn('), context);
  return context;
}

function pagingContext(responses, initialCons) {
  const calls = [];
  const notes = [];
  const old = connection('old', 720, 750);
  const pageBaseMs = baseMs + 720 * 60000;
  const savedTime = formatMs(pageBaseMs);
  const context = vm.createContext({
    Date: RealDate,
    routeLoading: false,
    routeCons: initialCons || [old],
    routeSearchErr: null,
    routeSel: { time: savedTime, start: {}, dest: {}, backend: 'droute' },
    routeSearchSeq: 0,
    routeActiveTab: 0,
    routeTabs: [{}],
    routePastSeenMs: null,
    routePastJumpMin: 10,
    ROUTE_PAST_BATCH: 5,
    ROUTE_PAST_JUMP_MAX_MIN: 240,
    routeSort: 'heur',
    routeCoordsOf: () => null,
    routeZubringerFix: value => value,
    routeMobWalkUpgrade: value => value,
    routeMobFeetTrim: value => value,
    routeAwayGoalDrop: value => value,
    routeFilterTransfers: value => value,
    routeSig: value => value.id,
    routeTripSearch: async () => {
      calls.push(context.routeSel.time);
      const response = responses[Math.min(calls.length - 1, responses.length - 1)] || [];
      return response.map(value => Object.assign({}, value));
    },
    renderRoutePanel: () => {},
    setLocNote: value => notes.push(value),
    routeUpdateChosen: () => {}
  });
  context.routeApplySort = list => list.slice().sort((a, b) => a.depAbsMsP - b.depAbsMsP);
  context.routeSortSet = key => {
    context.routeSort = key;
    context.routeCons = context.routeApplySort(context.routeCons);
    return true;
  };
  vm.runInContext(sourceBetween('async function routeMoreCons(', 'function routeUpdateChosen('), context);
  return { context, calls, notes, old, savedTime, pageBaseMs };
}

test('restores departure sort from local storage', () => {
  const context = vm.createContext({
    ROUTE_SORT_KEYS: ['heur', 'dep', 'arr', 'dur', 'chg'],
    localStorage: { getItem: () => 'dep' }
  });
  vm.runInContext(sourceBetween('let routeSort = "heur"', 'let routeNowMode = true'), context);
  assert.equal(vm.runInContext('routeSort', context), 'dep');
});

test('sorts by absolute departure when arrival order conflicts', () => {
  const context = sortContext();
  const lateArrival = connection('late-arrival', 600, 660);
  const earlyDeparture = connection('early-departure', 540, 720);
  const middle = connection('middle', 570, 630);
  const sorted = context.routeApplySort([lateArrival, earlyDeparture, middle]);
  assert.deepEqual(Array.from(sorted, value => value.id), ['early-departure', 'middle', 'late-arrival']);
});

test('offers a departure sort button', () => {
  const context = vm.createContext({ routeSort: 'dep' });
  vm.runInContext(sourceBetween('function routeSortBtn(', 'function routePagingRowHTML('), context);
  const rendered = context.routeSortBtn();
  assert.match(rendered, /data-rtsort="dep"/);
  assert.match(rendered, /Abfahrt/);
  assert.match(rendered, /achip on" data-rtsort="dep"/);
});

test('applies the sorted array in the sort click handler', () => {
  const block = sourceBetween('const rsort = e.target.closest("[data-rtsort]");', 'const rvars = e.target.closest("[data-rtvars]");');
  assert.match(block, /routeCons = routeApplySort\(routeCons\);/);
});

test('keeps the earliest departure as representative of a grouped route card', () => {
  const context = sortContext();
  const first = connection('first', 600, 701);
  const second = connection('second', 601, 702);
  first.dur = 200;
  first.chg = 5;
  second.dur = 1;
  first.secs[0].line = '50';
  second.secs[0].line = '50';
  first.secs.push({ kind: 'walk', mins: 20, distM: 1000 });
  const groups = context.routeGroups([first, second]);
  assert.equal(groups.length, 1);
  assert.equal(groups[0].rep.id, 'first');
});

test('keeps the earliest departure in the diversified result set', () => {
  const context = vm.createContext({
    ROUTE_CONS_GOAL: 10,
    ROUTE_DIV_STARTS: 3,
    ROUTE_SORT_MIN_N: 2,
    routeSort: 'dep',
    routeHeurStats: () => ({}),
    routeScore: value => value.depMin,
    routeArrMin: value => value.arrMin,
    routeFirstJnyKey: value => value.id,
    routeSig: value => value.id,
    routeDepCompare: (a, b) => a.depMin - b.depMin
  });
  vm.runInContext(sourceBetween('function routeDiversify(', 'function routeArrMin('), context);
  const values = Array.from({ length: 12 }, (_, index) => connection('c' + index, 600 + index, 800 - index));
  const shuffled = [values[5], values[7], values[2], values[9], values[4], values[11], values[3], values[8], values[6], values[10], values[1], values[0]];
  const result = context.routeDiversify(shuffled);
  assert.ok(Array.from(result).some(value => value.id === 'c0'));
});

test('later paging skips duplicates and early results instead of stopping immediately', async () => {
  const early = connection('early', 715, 745);
  const later = connection('later', 730, 760);
  const { context, calls, savedTime, pageBaseMs } = pagingContext([
    [connection('old', 720, 750), early],
    [later]
  ]);
  await context.routeMoreCons(1);
  assert.equal(calls.length, 2);
  assert.equal(calls[0], formatMs(pageBaseMs + 60000));
  assert.equal(calls[1], formatMs(pageBaseMs + 120000));
  assert.deepEqual(Array.from(context.routeCons, value => value.id), ['old', 'later']);
  assert.equal(context.routeSort, 'dep');
  assert.equal(context.routeSel.time, savedTime);
  assert.equal(context.routeLoading, false);
});

test('later paging looks past walk-only pages for a new transit connection', async () => {
  const old = connection('old', 720, 750);
  const oldWalk = connection('walk-old', 710, 738);
  oldWalk.secs = [{ kind: 'walk', mins: 28 }];
  const newWalk = connection('walk-new', 721, 749);
  newWalk.secs = [{ kind: 'walk', mins: 28 }];
  const later = connection('later', 730, 760);
  const { context, calls } = pagingContext([[newWalk], [later]], [old, oldWalk]);
  await context.routeMoreCons(1);
  assert.equal(calls.length, 2);
  assert.deepEqual(Array.from(context.routeCons, value => value.id), ['walk-old', 'old', 'later']);
  assert.equal(context.routeCons.some(value => value.id === 'walk-new'), false);
});

test('later paging filters an invalid transfer page before collecting it', async () => {
  const invalid = connection('invalid', 721, 751);
  invalid.secs = [
    { kind: 'jny', line: '22', dep: '19:29', arr: '19:34', tid: 3351468 },
    { kind: 'jny', line: '81', dep: '19:34', arr: '19:45', tid: 3345553 }
  ];
  const later = connection('later', 730, 760);
  const { context, calls } = pagingContext([[invalid], [later]]);
  context.routeFilterTransfers = list => list.filter(value => value.id !== 'invalid');
  await context.routeMoreCons(1);
  assert.equal(calls.length, 2);
  assert.deepEqual(Array.from(context.routeCons, value => value.id), ['old', 'later']);
});

test('earlier paging also switches to departure sort', async () => {
  const early = connection('early', 715, 745);
  const { context, calls } = pagingContext([[early]]);
  await context.routeMoreCons(-1);
  assert.equal(calls.length, 1);
  assert.deepEqual(Array.from(context.routeCons, value => value.id), ['early', 'old']);
  assert.equal(context.routeSort, 'dep');
});
