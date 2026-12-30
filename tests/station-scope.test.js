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

const HBF_LID = 'A=1@O=Kiel Hbf@X=10131427@Y=54314209@U=100@L=9049079@';
const ZOB_LID = 'A=1@O=Kiel ZOB@X=10133531@Y=54316933@U=100@L=9049311@';
const HAUPTBAHNHOF_LID = 'A=1@O=Kiel Hauptbahnhof@X=10130690@Y=54315503@U=100@L=9049076@';
const fixedMs = Date.parse('2026-12-27T12:00:00Z');
const RealDate = Date;
class MockDate extends RealDate {
  constructor(...args) {
    super(...(args.length ? args : [fixedMs]));
  }
  static now() {
    return fixedMs;
  }
}

function parent(name, extId, dhid, lid, lat = 54.316, lon = 10.133) {
  return { name, extId, lid, globalIdL: [{ id: dhid, type: 'A' }], isMainMast: true, meta: true,
    crd: { x: Math.round(lon * 1e6), y: Math.round(lat * 1e6) } };
}

function child(name, extId, dhid, parentIndex, lat = 54.316, lon = 10.133) {
  return { name, extId, lid: `A=1@O=${name}@L=${extId}@`, globalIdL: [{ id: dhid, type: 'A' }],
    mMastLocX: parentIndex, crd: { x: Math.round(lon * 1e6), y: Math.round(lat * 1e6) } };
}

function journey(jid, prodX, locX, time = '120000') {
  return { jid, prodX, locX, dirTxt: 'Testziel', stbStop: { locX, dTimeS: time, dPlatF: { txt: 'A1' } } };
}

function response(locL, prodL, jnyL) {
  return { svcResL: [{ err: 'OK', res: { common: { locL, prodL }, jnyL } }] };
}

function kielResponse() {
  const locs = [
    child('Kiel Hbf', '4970199', 'de:01002:49079::6b', 1, 54.31367, 10.130834),
    parent('Kiel Hbf', '9049079', 'de:01002:49079', HBF_LID, 54.314209, 10.131427),
    child('Kiel ZOB', '3400521', 'de:01002:49311::1', 3, 54.317445, 10.133755),
    parent('Kiel ZOB', '9049311', 'de:01002:49311', ZOB_LID, 54.316933, 10.133531),
    child('Kiel Hauptbahnhof', '3400076', 'de:01002:49076::B2', 5, 54.31534, 10.13115),
    parent('Kiel Hauptbahnhof', '9049076', 'de:01002:49076', HAUPTBAHNHOF_LID, 54.315503, 10.13069)
  ];
  const prods = [
    { name: 'Bus 200', number: '200', cls: 32 },
    { name: 'RE7', number: 'RE7', cls: 8 },
    { name: 'Bus 741', number: '741', cls: 32 }
  ];
  return response(locs, prods, [
    journey('train', 1, 0, '120200'),
    journey('zob-bus', 0, 2, '120300'),
    journey('hauptbahnhof-bus', 2, 4, '120400')
  ]);
}

function platformResponse(name, parentExtId, dhid, lid, count) {
  const locs = [];
  for (let i = 0; i < count; i++)
    locs.push(child(name, String(700000 + i), `${dhid}::${i}`, count, 54.35 + i / 10000, 10.07 + i / 10000));
  locs.push(parent(name, parentExtId, dhid, lid, 54.355, 10.071));
  const prods = [{ name: 'Bus 22', number: '22', cls: 32 }];
  const journeys = Array.from({ length: count }, (_, i) => journey(`trip-${i}`, 0, i, `1201${String(i).padStart(2, '0')}`));
  return response(locs, prods, journeys);
}

function mappingContext(res) {
  const context = vm.createContext({
    dbNow: () => ({ date: '20261227', time: '120000' }),
    dbFetch: async () => res,
    dbStopOf: () => ({ lid: HBF_LID }),
    dbHHMM: value => String(value || '').slice(0, 2) + ':' + String(value || '').slice(2, 4),
    dbRelMin: () => 1,
    hafasJidDate: (jid, fallback) => fallback,
    hafasAbsMs: (date, value) => fixedMs + Number(String(value).slice(0, 2)) * 3600000 + Number(String(value).slice(2, 4)) * 60000
  });
  vm.runInContext(sourceBetween('function hafasLidExtId(', 'async function dbDepartures('), context);
  vm.runInContext(sourceBetween('async function dbDepartures(', '/* v1.5.0 REMDEP-START'), context);
  vm.runInContext(sourceBetween('async function rsDepsNahsh(', 'async function rsResolveVBB('), context);
  vm.runInContext(sourceBetween('async function nahshBoardEntries(', 'function nearbyAnchorMs('), context);
  return context;
}

function nearbyContext() {
  const context = vm.createContext({
    Date: MockDate,
    depAtAnchorMs: () => 0,
    depFilterOk: () => true,
    escapeHtml: value => String(value).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])),
    dfrServiceNumbersHTML: () => '',
    formatDist: value => Math.round(value) + ' m',
    dist: (a, b) => Math.abs((a.lat || 0) - (b.lat || 0)) * 100000 + Math.abs((a.lon || 0) - (b.lon || 0)) * 100000,
    DB_STOPS: [{ sn: 'DB:9049079', lid: HBF_LID }],
    selectStop: sn => { context.selected = sn; },
    remoteStops: new Map(),
    openRemoteTab: remote => { context.opened = remote; },
    stops: [],
    nahshLocCache: {},
    rsFold: value => String(value || '').toLowerCase().replace(/[^a-z0-9äöüß]/g, ''),
    dfrNameMatch: (a, b) => {
      const fold = value => String(value || '').toLowerCase().replace(/[^a-z0-9]/g, '');
      const left = fold(a), right = fold(b);
      return left && right && Math.min(left.length, right.length) >= 4 && (left.endsWith(right) || right.endsWith(left));
    },
    RS_PREFIX: 'RS:',
    rsNormalizeHit: hit => hit,
    svcForCoords: () => 'nahsh',
    renderPanels: () => {},
    viewOf: () => null,
    isDB: () => false,
    isRS: () => true,
    dbStopOf: () => null,
    nahshLocFor: async () => null
  });
  vm.runInContext(sourceBetween('function hafasLidExtId(', 'function hafasTrainNumber('), context);
  vm.runInContext(sourceBetween('function nearbyAnchorMs(', '// Geplante KVG-Busabfahrten'), context);
  return context;
}

test('limits a ZOB board to its own parent station and keeps nearby entries optional', async () => {
  const context = mappingContext(kielResponse());
  const exact = await context.nahshBoardEntries(ZOB_LID, new Date(fixedMs), '511');
  assert.equal(exact.length, 1);
  assert.equal(exact[0].line, '200');
  assert.equal(exact[0].scopeMatch, true);
  assert.equal(exact[0].station.extId, '9049311');
  const all = await context.nahshBoardEntries(ZOB_LID, new Date(fixedMs), '511', true);
  assert.equal(all.length, 3);
  assert.deepEqual(Array.from(all, e => e.scopeMatch), [false, true, false]);
  assert.deepEqual(Array.from(all, e => e.station.extId), ['9049079', '9049311', '9049076']);
});

test('applies the same station scope to the remote live mapping', async () => {
  const context = mappingContext(kielResponse());
  const exact = await context.rsDepsNahsh({ lid: ZOB_LID });
  assert.equal(exact.length, 1);
  assert.equal(exact[0].station.extId, '9049311');
  const all = await context.rsDepsNahsh({ lid: ZOB_LID }, true);
  assert.equal(all.length, 3);
  assert.equal(all[0].scopeMatch, false);
  assert.equal(all[0].station.extId, '9049079');
});

test('keeps every platform of An der Au and Schneiderkamp through the shared parent relation', async () => {
  const cases = [
    ['Kiel An der Au', '9048969', 'de:01002:48969', 'A=1@O=Kiel An der Au@L=9048969@', 2],
    ['Kiel Schneiderkamp', '9049230', 'de:01002:49230', 'A=1@O=Kiel Schneiderkamp@L=9049230@', 4]
  ];
  for (const [name, extId, dhid, lid, count] of cases) {
    const context = mappingContext(platformResponse(name, extId, dhid, lid, count));
    const entries = await context.nahshBoardEntries(lid, new Date(fixedMs), '32');
    assert.equal(entries.length, count, name);
    assert.equal(new Set(entries.map(e => e.station.key)).size, 1, name);
    assert.ok(entries.every(e => e.scopeMatch === true && e.station.extId === extId), name);
  }
});

test('does not deduplicate different stations before the exact scope filter', async () => {
  const res = kielResponse();
  res.svcResL[0].res.jnyL[0].jid = 'shared-trip';
  res.svcResL[0].res.jnyL[1].jid = 'shared-trip';
  const context = mappingContext(res);
  const exact = await context.rsDepsNahsh({ lid: ZOB_LID });
  assert.equal(exact.length, 1);
  assert.equal(exact[0].station.extId, '9049311');
});

test('treats a null parent index as missing instead of station zero', () => {
  const context = vm.createContext({});
  vm.runInContext(sourceBetween('function hafasLidExtId(', 'function hafasTrainNumber('), context);
  const locs = [{ name: 'wrong' }, { name: 'right' }];
  const loc = { name: 'right', mMastLocX: null };
  assert.equal(context.hafasParentLoc(locs, loc), loc);
});

test('groups nearby departures by station and renders separate selectable station headers', async () => {
  const mapping = mappingContext(kielResponse());
  const entries = await mapping.nahshBoardEntries(ZOB_LID, new Date(fixedMs), '511', true);
  const context = nearbyContext();
  const view = {
    stop: { shortName: 'RS:9049311', name: 'Kiel ZOB', lat: 54.316933, lon: 10.133531 },
    nearby: true,
    nearbyDeps: entries,
    nearbyStations: Object.fromEntries(entries.map(e => [e.station.key, e.station])),
    nearbyTs: fixedMs,
    nearbyAtMs: 0
  };
  const groups = context.nearbyStationGroups(view);
  assert.equal(groups.length, 2);
  assert.deepEqual(Array.from(groups, g => g.station.extId).sort(), ['9049076', '9049079']);
  const panel = context.nearbyPanelHTML(view);
  assert.equal((panel.match(/data-nearby-station=/g) || []).length, 2);
  assert.match(panel, /dhid:de:01002:49079/);
  assert.match(panel, /dhid:de:01002:49076/);
  assert.doesNotMatch(panel, /data-nearby-station="dhid:de:01002:49311"/);
  assert.match(panel, /öffnen/);
});

test('opens existing DB stations and creates selectable remote tabs for other nearby stations', async () => {
  const mapping = mappingContext(kielResponse());
  const entries = await mapping.nahshBoardEntries(ZOB_LID, new Date(fixedMs), '511', true);
  const context = nearbyContext();
  const hbf = entries.find(e => e.station.extId === '9049079').station;
  const zob = entries.find(e => e.station.extId === '9049311').station;
  context.openNearbyStation(hbf);
  assert.equal(context.selected, 'DB:9049079');
  context.openNearbyStation(zob);
  assert.equal(context.opened.shortName, 'RS:9049311');
  assert.equal(context.opened.lid, ZOB_LID);
});

test('opens a matching local station instead of creating a duplicate remote tab', async () => {
  const mapping = mappingContext(kielResponse());
  const entries = await mapping.nahshBoardEntries(ZOB_LID, new Date(fixedMs), '511', true);
  const context = nearbyContext();
  const hauptbahnhof = entries.find(e => e.station.extId === '9049076').station;
  context.stops.push({ shortName: '2387', name: 'Hauptbahnhof', lat: 54.315563, lon: 10.131113 });
  context.openNearbyStation(hauptbahnhof);
  assert.equal(context.selected, '2387');
  assert.equal(context.opened, undefined);
});

test('paginates on raw board results before applying the exact station filter', async () => {
  const t0 = Date.parse('2026-12-27T00:00:00Z');
  const other = Array.from({ length: 120 }, (_, i) => ({
    absMs: t0 + i * 60000, scopeMatch: false, line: '200', direction: 'Testziel', station: { key: 'other' }
  }));
  const own = [{ absMs: t0 + 121 * 60000, scopeMatch: true, line: '200', direction: 'Kiel ZOB', station: { key: 'own' } }];
  const calls = [];
  const context = vm.createContext({
    packLidOf: async () => 'lid',
    nahshBoardEntries: async (lid, date, mask, includeNearby) => {
      calls.push(includeNearby);
      return calls.length === 1 ? other : own;
    },
    followNormLine: line => String(line).toLowerCase().replace(/^bus\s+/i, '').replace(/\s+/g, ''),
    packDirMatch: () => true
  });
  vm.runInContext(sourceBetween('async function packSchedDayOfSrc(', 'async function packSchedOf('), context);
  const result = await context.packSchedDayOfSrc({ line: '200', dir: 'Kiel ZOB' }, 'nahsh', new Date(t0));
  assert.equal(calls.length, 2);
  assert.ok(calls.every(value => value === true));
  assert.equal(result.length, 1);
  assert.equal(result[0].ms, own[0].absMs);
  assert.match(html, /nahshBoardEntries\(lid, tQ, 511, true\)/);
  assert.match(html, /const rtNear = scoped\.some/);
});
