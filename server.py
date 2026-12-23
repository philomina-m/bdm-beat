#!/usr/bin/env python3
"""BDM Beat: stdlib-only. Run: python3 server.py  ->  http://localhost:8000"""
import csv, json, math, os, re, statistics, collections, datetime as dt
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, 'data')
VLOG = os.path.join(DATA, 'new_visits.jsonl')
TOWN = {'cbe':'coimbatore','tiruppur':'tirupur','nellai':'tirunelveli','tiruchirappalli':'trichy','mdu':'madurai','tanjore':'thanjavur','madras':'chennai'}
GPS_OK_M, NEIGHBOUR_M = 100, 60

def rows(n): return list(csv.DictReader(open(os.path.join(DATA, n), encoding='utf-8-sig', newline='')))
def pdate(s):
    for f in ('%Y-%m-%d', '%d/%m/%Y'):
        try: return dt.datetime.strptime(s.strip(), f).date()
        except ValueError: pass
def town(s): t = s.strip().lower(); return TOWN.get(t, t)
def last10(s): d = re.sub(r'\D', '', s or ''); return d[-10:] if len(d) >= 10 else ''
def num(s):
    try: return float(s)
    except (TypeError, ValueError): return None
def hav(a, b, c, d):
    p = math.radians; x = math.sin(p(c-a)/2)**2 + math.cos(p(a))*math.cos(p(c))*math.sin(p(d-b)/2)**2
    return 2*6371000*math.asin(math.sqrt(x))

# ---------- load & clean ----------
BDMS = {r['BDM Code']: dict(code=r['BDM Code'], name=r['Name'], town=town(r['Territory'])) for r in rows('bdms.csv')}
BDM_OF_TOWN = {b['town']: c for c, b in BDMS.items()}
OUT = {}
for r in rows('outlets.csv'):
    cr = r['Credit Days'].strip().lower().replace(' days', '')
    OUT[r['Outlet Code']] = dict(code=r['Outlet Code'], name=r['Outlet Name'].strip() or '(unnamed outlet)', type=r['Type'].strip(),
        town=town(r['Town']), owner=r['Owner Name'].strip(), phone=last10(r['Phone']), credit='COD' if cr in ('0', 'cod') else (cr or '?'),
        lat=num(r['Latitude']), lon=num(r['Longitude']), master_status=r['Status'].strip().lower() or 'unknown')
    OUT[r['Outlet Code']]['bdm'] = BDM_OF_TOWN.get(OUT[r['Outlet Code']]['town'])
BILL = collections.defaultdict(dict)
for r in rows('billing-monthly.csv'): BILL[r['Outlet Code']][r['Month']] = float(r['Value'])
MONTHS = sorted({m for d in BILL.values() for m in d}); LAST, PREV = MONTHS[-1], MONTHS[-2]
BILL = dict(BILL)
TOT = {c: sum(BILL[c].values()) for c in BILL}
_cum, TOP80 = 0, set()
for c, v in sorted(TOT.items(), key=lambda x: -x[1]):
    if _cum < .8 * sum(TOT.values()): TOP80.add(c); _cum += v
OLD = []
for r in rows('visit-log.csv'):
    d = pdate(r['Visit Date']); OLD.append(dict(id=r['Visit ID'], bdm=r['BDM Code'], code=r['Outlet Code'], date=d, time=r['Check In'] or '',
        mins=int(r['Duration (mins)']) if r['Duration (mins)'] else None, remark=r['Remarks']))
# neighbours: outlets that could be mistaken for each other at the counter
NEIGH = collections.defaultdict(list); G = [o for o in OUT.values() if o['lat'] is not None]
for i, a in enumerate(G):
    for b in G[i+1:]:
        if abs(a['lat']-b['lat']) < .001 and hav(a['lat'], a['lon'], b['lat'], b['lon']) <= NEIGHBOUR_M:
            NEIGH[a['code']].append(b['code']); NEIGH[b['code']].append(a['code'])

def new_visits():
    if not os.path.exists(VLOG): return []
    return [json.loads(l) for l in open(VLOG) if l.strip()]
def last_visits():
    lv = {}
    for v in OLD: lv[v['code']] = max(lv.get(v['code'], v['date']), v['date'])
    for v in new_visits(): lv[v['code']] = max(lv.get(v['code'], dt.date.min), dt.date.fromisoformat(v['date']))
    return lv
def asof(): return max([v['date'] for v in OLD] + [dt.date.fromisoformat(v['date']) for v in new_visits()])

CHECK = {  # never more than five, different by outlet type
 'General Trade': [('review','Went through last month vs this month with the owner'),('barrier','Found what is holding them back'),('support','Agreed help: scheme, margin or beat frequency'),('collect','Asked for what is owed'),('order','Got the next order (date + quantity)')],
 'Premium Reseller': [('review','Reviewed last month vs this month, launch-model sell-through'),('barrier','Found what is holding them back'),('support','Agreed help: demo units, display, launch stock'),('collect','Asked for what is owed'),('order','Got the next order (date + quantity)')],
 'Mobile Specialist': [('review','Reviewed last month vs this month by model mix'),('barrier','Found what is holding them back'),('support','Agreed help: fast-mover availability, EMI/finance offers'),('collect','Asked for what is owed'),('order','Got the next order (date + quantity)')],
 'Multi-Yard': [('review','Reviewed each yard: last month vs this month'),('barrier','Found which yard is lagging and why'),('support','Agreed help: yard-wise stock, credit limit'),('collect','Asked for what is owed'),('order','Got the next order, split by yard')]}

def inr(v): return f"₹{v/1e5:.1f}L"
def beat(bdm):
    t = BDMS[bdm]['town']; lv = last_visits(); today = asof(); res = []
    for o in OUT.values():
        if o['town'] != t: continue
        vals = [BILL.get(o['code'], {}).get(m, 0) for m in MONTHS]; last, prev = vals[-1], vals[-2]
        nz = [x for x in vals if x > 0]; ds = (today - lv[o['code']]).days if o['code'] in lv else 99
        mult = 1 + min(ds, 42) / 14
        if last > 0:
            state = 'billing'; score = statistics.mean(nz) * mult
            if prev > 0 and last < .7 * prev: score *= 1.4; why = f"Down {round(100*(1-last/prev))}% on last month ({inr(prev)} to {inr(last)}). Find out why."
            else: why = f"Billing {inr(last)} last month; steady account worth protecting." if ds < 21 else f"Billing {inr(last)} last month, not visited for {ds} days."
        elif nz:
            state = 'lapsed'; score = statistics.mean(nz) * .8 * mult
            why = f"Used to bill ~{inr(statistics.mean(nz))}/month, nothing in {LAST}. Win-back."
        else:
            state = 'never'; score = 1000 * mult; why = "No billing in 6 months. Check if still trading before spending time."
        res.append(dict(o, state=state, score=round(score), why=why, last=last, prev=prev, days_since=ds if ds != 99 else None,
            neighbours=[OUT[c]['name'] for c in NEIGH.get(o['code'], [])], needs_owner_check=bool(NEIGH.get(o['code'])) or o['lat'] is None,
            owner_hint=None, checklist=CHECK.get(o['type'], CHECK['General Trade']), top=o['code'] in TOP80, phone=None))
    res.sort(key=lambda x: -x['score']); return res

def save_visit(b):
    o = OUT[b['code']]; reasons = []
    d = hav(float(b['lat']), float(b['lon']), o['lat'], o['lon']) if b.get('lat') is not None and o['lat'] is not None else None
    if b.get('lat') is None: reasons.append('no GPS fix')
    elif d is None: pass  # no pin on file: the owner's phone digits are the proof
    elif d > GPS_OK_M: reasons.append(f'{round(d)} m from the outlet')
    if NEIGH.get(o['code']) or o['lat'] is None:
        if not o['phone']: reasons.append('no owner phone on file to confirm')
        elif b.get('owner_last4') != o['phone'][-4:]: reasons.append('owner phone digits missing or wrong (shared-wall / no-coords outlet)')
    ticks = sum(1 for k, _ in CHECK.get(o['type'], CHECK['General Trade']) if b.get('checks', {}).get(k))
    rec = dict(id='N%05d' % (len(new_visits()) + 1), code=o['code'], bdm=b['bdm'], date=dt.date.today().isoformat(), at=dt.datetime.now().isoformat(timespec='seconds'),
        dist_m=None if d is None else round(d), verified=not reasons, reasons=reasons, ticks=ticks, checks=b.get('checks', {}), barrier=b.get('barrier', ''),
        support=b.get('support', ''), collected=b.get('collected') or 0, next_order=b.get('next_order', ''))
    open(VLOG, 'a').write(json.dumps(rec) + '\n'); return rec

def audit():
    per = collections.defaultdict(collections.Counter); seen = set(); lv = {}
    for v in sorted(OLD, key=lambda x: (x['bdm'], x['code'], x['date'], x['time'])):
        p = per[v['bdm']]; o = OUT[v['code']]; f = []
        if o['town'] != BDMS[v['bdm']]['town']: f.append('outside own territory')
        if v['date'].weekday() == 6: f.append('Sunday')
        if (v['bdm'], v['code'], v['date']) in seen: f.append('repeat same outlet same day')
        seen.add((v['bdm'], v['code'], v['date']))
        h = int(v['time'][:2]) if v['time'] else None
        if h is not None and (h < 8 or h >= 20): f.append('odd hour')
        if v['remark'] == 'shop closed' and (v['mins'] or 0) >= 15: f.append('shop closed but 15+ min logged')
        p['n'] += 1; p['flagged'] += bool(f); p['top'] += v['code'] in TOP80; p['never'] += v['code'] not in BILL
        for x in f: p[x] += 1
        lv[v['code']] = max(lv.get(v['code'], v['date']), v['date'])
    today = asof(); tot = sum(p['n'] for p in per.values())
    quiet = collections.Counter(o['bdm'] for o in OUT.values() if BILL.get(o['code'], {}).get(LAST, 0) > 0 and (today - lv.get(o['code'], dt.date.min)).days > 30)
    nv = new_visits()
    return dict(asof=str(today), month=LAST, visits=tot, flagged=sum(p['flagged'] for p in per.values()), top_n=len(TOP80),
        top_visit_share=round(100 * sum(p['top'] for p in per.values()) / tot, 1), never_n=sum(1 for o in OUT if o not in BILL),
        never_visit_share=round(100 * sum(p['never'] for p in per.values()) / tot, 1), billing_now=sum(1 for c in BILL if BILL[c].get(LAST, 0) > 0),
        quiet_billers=sum(quiet.values()), neighbours=sum(1 for c in NEIGH if NEIGH[c]), no_coords=sum(1 for o in OUT.values() if o['lat'] is None),
        new=dict(n=len(nv), verified=sum(v['verified'] for v in nv), avg_ticks=round(statistics.mean([v['ticks'] for v in nv]), 1) if nv else None),
        bdms=[dict(code=c, name=BDMS[c]['name'], town=BDMS[c]['town'], n=p['n'], flagged_pct=round(100*p['flagged']/p['n']), top_pct=round(100*p['top']/p['n']),
                   never_pct=round(100*p['never']/p['n']), quiet=quiet[c], flags={k: p[k] for k in ('outside own territory','Sunday','repeat same outlet same day','odd hour','shop closed but 15+ min logged')})
              for c, p in sorted(per.items())])

class H(BaseHTTPRequestHandler):
    def send(self, body, ct='application/json', code=200):
        b = body if isinstance(body, bytes) else json.dumps(body, default=str).encode()
        self.send_response(code); self.send_header('Content-Type', ct); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        if u.path == '/api/bdms': return self.send(list(BDMS.values()))
        if u.path == '/api/beat' and q.get('bdm', [''])[0] in BDMS: return self.send(beat(q['bdm'][0]))
        if u.path == '/api/manager': return self.send(audit())
        if u.path in ('/', '/index.html'): return self.send(open(os.path.join(HERE, 'static', 'index.html'), 'rb').read(), 'text/html; charset=utf-8')
        self.send({'error': 'not found'}, code=404)
    def do_POST(self):
        if self.path != '/api/visit': return self.send({'error': 'not found'}, code=404)
        try:
            b = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))))
            assert b['code'] in OUT and b['bdm'] in BDMS
        except Exception: return self.send({'error': 'bad request'}, code=400)
        self.send(save_visit(b))
    def log_message(self, *a): pass

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8000))
    print(f"{len(OUT)} outlets, {len(BDMS)} BDMs, {len(OLD)} old visits, data to {asof()}. Open http://localhost:{port}")
    ThreadingHTTPServer(('0.0.0.0', port), H).serve_forever()
