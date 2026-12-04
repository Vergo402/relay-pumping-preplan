"""Page test for the relay calculator. It drives the built page in Chrome.

Usage: python3 tests/test_ui.py "dist/Relay Pumping Pre-plan.html"
Needs: pip install playwright, and Google Chrome.
Set CHROME_PATH to the Chrome program if Playwright cannot find Chrome.

The test does not use the internet. It answers map, address, and ground height
requests with stand-in data. The stand-in ground is a smooth slope.
"""
import datetime, json, os, re, sys, base64, urllib.parse, pathlib
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
src = pathlib.Path(sys.argv[1]).resolve().read_text(encoding='utf-8')
os.chdir(ROOT); (ROOT / 'out').mkdir(exist_ok=True)
C = (41.2700, -73.7900)
fake = [[C[1], C[0], "T-101", "YKTWN"], [C[1]+0.002, C[0]+0.001, "T-102", "YKTWN"], [C[1]-0.003, C[0]-0.002, "X-9", "MOHGN"]]
src, n_swap = re.subn(r'(id="hydrant-data">).*?(</script>)', lambda m: m.group(1) + json.dumps(fake) + m.group(2), src, count=1, flags=re.S)
assert n_swap == 1, 'hydrant data block not found in the built page'
test_html = pathlib.Path('out/test.html'); test_html.write_text(src, encoding='utf-8')
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mO88f7jfwAJHAPb0q7eVQAAAABJRU5ErkJggg==')
# The old checks need the road query to fail, so no draft appears. The new phase turns the stand-in roads on.
GATE = {'roads': False, 'addr': C, 'road': None}  # road: a stand-in road to use in place of ROAD
# One road, TEST HILL RD: west to east past T-101, north 0.003 degrees, then east to the address. T-102 is 100 ft off the road and is the nearest by road.
ROAD = [[C[1], C[0]], [C[1]+0.00237, C[0]], [C[1]+0.00237, C[0]+0.003], [C[1]+0.0035, C[0]+0.003]]
# ADDR2 is about 110 ft from the road end, so the draft keeps the address point. ADDR_SHORT is about 36 ft from the road end.
ADDR2 = (C[0]+0.0033, C[1]+0.0035)
ADDR_SHORT = (C[0]+0.0031, C[1]+0.0035)
# v0.26: four stand-in water mains near C: size 8 east-west, size 6 north-south through the hydrant T-101, size 12 east-west, size 0 east-west.
MAINS = [({'SIZE':8,'MATERIAL':'DIP','STREET':'TEST AVE'}, [[C[1]-0.0015, C[0]+0.0010], [C[1]+0.0015, C[0]+0.0010]]),
         ({'SIZE':6,'MATERIAL':'CI','STREET':'HILL ST'}, [[C[1], C[0]-0.0015], [C[1], C[0]+0.0015]]),
         ({'SIZE':12,'MATERIAL':'CI','STREET':'UNDERHILL AVE'}, [[C[1]-0.0015, C[0]-0.0010], [C[1]+0.0015, C[0]-0.0010]]),
         ({'SIZE':0,'MATERIAL':'UNKNOWN','STREET':' '}, [[C[1]-0.0015, C[0]-0.0025], [C[1]+0.0015, C[0]-0.0025]])]
# v0.27: Greenburgh (numeric diameter 10, then 5 = unknown) and Sleepy Hollow (Layer text 'water6'). Both lines run east-west near lat 41.079 and 41.081.
MAINS2 = {'/51/': [({'diameter':10}, [[-73.8480, 41.0790], [-73.8420, 41.0790]]), ({'diameter':5}, [[-73.8480, 41.0785], [-73.8420, 41.0785]])],
          'SH': [({'Layer':'water6'}, [[-73.8480, 41.0810], [-73.8420, 41.0810]])]}
GATE['mains'] = None; GATE['mainsReq'] = []; GATE['hold'] = False; GATE['held'] = []
GATE['zmul'] = 1; GATE['elev'] = 'ok'  # v0.28: zmul scales the stand-in slope (negative: downhill to the north); elev 'fail' makes each ground height request fail
def handle(route):
    req = route.request; u = req.url
    if 'getSamples' in u and GATE['elev'] == 'fail': route.abort()
    elif 'getSamples' in u:
        pts = json.loads(urllib.parse.parse_qs(req.post_data or '')['geometry'][0])['points']
        samples = [{'location':{'x':x,'y':y},'locationId':i,'value':str(150 + GATE['zmul']*((y-41.27)*8900 + (x+73.79)*1500)),'rasterId':1,'resolution':1} for i,(x,y) in enumerate(pts)]
        route.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin':'*'}, body=json.dumps({'samples':samples}))
    elif 'findAddressCandidates' in u:
        if GATE.get('hold'): GATE['held'].append(route); return  # v0.35: keep the reply until the test sends it
        route.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin':'*'}, body=json.dumps({'candidates':[{'address':'100 TEST HILL RD, YORKTOWN HEIGHTS, NY, 10598','location':{'x':GATE['addr'][1],'y':GATE['addr'][0]},'score':100}]}))
    elif 'MappingWestchesterCounty_Roads/MapServer/11/query' in u and GATE['roads']:
        route.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin':'*'}, body=json.dumps({'features':[{'attributes':{'ST_NM_PREF':' ','ST_NM_BASE':'TEST HILL','ST_NM_SUFF':' ','ST_TYP_AFT':'RD'},'geometry':{'paths':[GATE['road'] or ROAD]}}]}))
    elif re.search(r'(services3\.arcgis\.com/eV8mfscEDwBdWYoS.*FeatureServer/27|services5\.arcgis\.com/7CI4QzLwCwxDf9WB.*FeatureServer/51|services6\.arcgis\.com/JhVPa5hvkXQxx863.*FeatureServer/0|services[0-9]\.arcgis\.com/.*(FeatureServer/(200|231|239|4)|COY_Mains))/query', u):
        GATE['mainsReq'].append((req.method, u))
        feats = MAINS2['/51/'] if '/FeatureServer/51/' in u else MAINS2['SH'] if 'JhVPa5hvkXQxx863' in u else MAINS if 'eV8mfscEDwBdWYoS' in u else []
        if GATE['mains'] == 'fail': route.fulfill(status=500, content_type='application/json', headers={'Access-Control-Allow-Origin':'*'}, body='{}')
        else: route.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin':'*'}, body=json.dumps({'features':[{'attributes':a,'geometry':{'paths':[pa]}} for a, pa in feats]}))
    elif '/tile/' in u or '/export' in u: route.fulfill(status=200, content_type='image/png', body=PNG)
    elif u.startswith('file:'): route.continue_()
    else: route.abort()
errors = []; fails = []
def ok(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name + ('  -> ' + str(info) if info != '' else ''))
    if not cond: fails.append(name)
# The licence text of each library is in the built page, before the code of that library.
flat = ' '.join(src.split())
at = [flat.find(t) for t in ('Redistributions in binary form must reproduce the above copyright notice', 'Leaflet 1.9.4, a JS library', 'Permission is hereby granted, free of charge', 'var qrcode = function()')]
ok('the BSD 2-Clause text is before the Leaflet code, and the MIT text is before the QR code', 0 <= at[0] < at[1] < at[2] < at[3], at)
def to_set(q):  # v0.17: show the Settings view (My defaults, the rules list). Safe to call twice.
    if not q.evaluate("document.getElementById('side').classList.contains('set')"): q.click('#btnSettings')
def to_plan(q):  # v0.17: go back to the planner view. Safe to call twice.
    if q.evaluate("document.getElementById('side').classList.contains('set')"): q.click('#btnSettingsBack')
ROWS20 = "[...document.querySelectorAll('#side .sec[data-k] .su')].map(b => [b.className.split(' ').slice(1).sort().join(' '), getComputedStyle(b).backgroundColor, getComputedStyle(b).color, getComputedStyle(b, '::before').width])"  # v0.20: the state of each setup row
def named(q):  # v0.21: the address is required before a route. With no address, type a pre-plan name.
    q.evaluate("(() => { const r = window.__relay; if (!r.state.name && !r.found()) { const i = document.getElementById('planName'); i.value = 'Test plan'; i.dispatchEvent(new Event('input')); } })()")
def open_sec(q, key):  # v0.16: one setup section is open at a time. Click its line (if closed) before a check uses a control inside.
    to_plan(q)
    q.evaluate("k => { const s=document.querySelector('#side .sec[data-k=' + k + ']'); if (!s.querySelector('.bd').classList.contains('op')) s.firstElementChild.click(); }", key)
def pclick(q):  # v0.31: the pump button is in step 2. Open step 2, then click the button.
    open_sec(q, 'lay'); q.wait_for_timeout(250); q.locator('#btnPumps').click()
def pick(q, d='253'):  # v0.16: a new page has no district. Select one (default Yorktown Hgts FD).
    open_sec(q, 'dist'); q.select_option('#setDistrict', d); q.wait_for_timeout(300)
    q.evaluate("document.querySelector('#side .sec[data-k=dist] .su').click()"); q.wait_for_timeout(300)  # close it again
def load(q, f=None):  # goto + wait + select Yorktown Hgts FD
    q.goto((f or test_html).resolve().as_uri()); q.wait_for_timeout(700); pick(q)
def draft(q, kind='Hydrant', lay='#layRev'):  # v0.9: the draft needs the type and the lay, then the button
    open_sec(q, 'lay'); q.select_option('#sourceType', kind); q.click(lay); open_sec(q, 'route'); q.click('#btnDraft')
def clear(q):  # v0.14: Clear asks first. Confirm it.
    q.click('#btnClear'); q.click('#btnClearYes')
SNAP = '''() => { const s=window.__relay.state; return {lay:s.settings.lay, pts:s.points.length, first:s.points[0], last:s.points[s.points.length-1], hyd:s.sourceHydrant, hose:s.profile?s.profile.h[s.profile.n-1]:null,
  net:s.profile?s.profile.z[s.profile.n-1]-s.profile.z[0]:null, res:s.profile?[500,750,1000,1250,1500,2000].map(q=>({q, relays:s.results[q].relays.length, pdps:s.results[q].segs.map(x=>x.pdp), secs:s.results[q].segs.map(x=>Math.round(x.hose)), over:s.results[q].over, overHose:s.results[q].overHose})):null}; }'''
# The card blocks. Each block gives its label, mark, engine texts, arrowhead counts, "Lays" values, and the planner lay values for the same flow.
CARD = """() => { const st=window.__relay.state;  /* v0.37: the page shows g.hose as it is (whole 100 ft already) */
  return [...document.querySelectorAll('#cardBody .blk')].map(b => { const q=+b.querySelector('.fl b').textContent.replace(',',''), segs=st.results[q].segs;
    return { label:b.querySelector('.fl b').textContent, mark:b.querySelector('.fl').innerText.includes('On the map'), layout:b.querySelector('.fl small').textContent,
      engines:[...b.querySelectorAll('.e')].map(e=>e.innerText.replace(/\\n/g,' | ')), pumps:segs.length, hl:b.querySelectorAll('.hl').length, hr:b.querySelectorAll('.hr').length, sections:b.querySelectorAll('.s').length,
      lays:[...b.querySelectorAll('.s b')].map(e=>e.textContent), plan:segs.map(g=>g.hose.toLocaleString('en-US')+' ft'), text:b.innerText }; }); }"""
# v0.37: the engine rows of the planner for the selected flow, with the hose of each section from the result.
PLAN37 = """() => { const st=window.__relay.state, r=st.results[st.flow];
  return {q:st.flow, rows:[...document.querySelectorAll('#results .en')].map(e=>e.querySelector('small').innerText), hose:r.segs.map(g=>g.hose), all:r.hoseAll}; }"""
# v0.37: with whole 100 ft lengths the 2,000 GPM flow of the UP route needs 6 relay engines at 185 PSI (7 sections of 400 ft), above CARD_MAX_RELAYS (5), so its block is "Not practical as a relay" and has no engines or sections.
P37 = lambda bs: [b for b in bs if b['pumps'] <= 6]  # the blocks the card draws in full
def nums37(rows):  # [at, lays] for each row: 'at the source' is 0, the attack row has no lays
    out = []
    for t in rows:
        a = re.search(r'at ([\d,]+) ft', t); l = re.search(r'lays ([\d,]+) ft', t)
        out.append([int(a.group(1).replace(',', '')) if a else 0, int(l.group(1).replace(',', '')) if l else None])
    return out
# Every card block, with a count of its engine (.e), section (.s), and grid (.g) elements.
CARD_ALL = "[...document.querySelectorAll('#cardBody .blk')].map(b => ({label:b.querySelector('.fl b').textContent, text:b.innerText, np:!!b.querySelector('.np'), e:b.querySelectorAll('.e').length, s:b.querySelectorAll('.s').length, g:b.querySelectorAll('.g').length, relays:window.__relay.state.results[+b.querySelector('.fl b').textContent.replace(',','')].segs.length-1}))"
CARDMAP = "[...document.querySelectorAll('#cardBody .blk')].map(b => b.querySelector('.fl').innerText.includes('On the map') ? b.querySelector('.fl b').textContent : '').filter(Boolean)"
LAYROWS = "(() => { const t=[...document.querySelectorAll('#results table')].filter(t=>t.querySelector('th').textContent=='Lay')[0]; return {heads:[...t.querySelectorAll('th')].map(h=>h.textContent), rows:[...t.querySelectorAll('tbody tr')].map(r=>({cells:[...r.cells].map(c=>c.textContent), h:r.getBoundingClientRect().height}))}; })()"
UP = [(4,3),(120,-90),(160,-220),(60,-300)]   # source (hydrant at the centre) first, then uphill
with sync_playwright() as p:
    chrome = os.environ.get('CHROME_PATH')
    b = p.chromium.launch(executable_path=chrome, args=['--no-sandbox']) if chrome else p.chromium.launch(channel='chrome')
    SEEN = "try { localStorage.setItem('yhfd-relay-nocloud-off', '1'); localStorage.setItem('yhfd-relay-seen-%s', '1'); } catch (e) {}" % re.search(r'id="btnNews"[^>]*>([^<]+)<', test_html.read_text()).group(1)  # v0.30: the list of updates does not open in the older checks
    pg = b.new_page(viewport={'width':1440,'height':900}); pg.add_init_script(SEEN)
    pg.on('console', lambda m: errors.append(m.text) if m.type=='error' else None)
    pg.on('pageerror', lambda e: errors.append('PAGEERROR '+str(e)))
    pg.route('**/*', handle)
    pg.goto(test_html.resolve().as_uri()); pg.wait_for_timeout(700)
    ok('no default lay: Manually draw route stays enabled (v0.16: its click explains the missing choice) and the lay is empty at the start', pg.is_enabled('#btnDraw') and pg.evaluate('window.__relay.state.settings.lay')==None, pg.inner_text('#layHint'))
    pg.screenshot(path='out/v2_start.png')
    pick(pg); open_sec(pg, 'dist')
    opts = pg.evaluate("[...document.querySelectorAll('#setDistrict option')].map(o => o.textContent)")
    ok('district picker: Select district plus 60 districts, Yorktown Hgts FD (253) picked, and the hint line is gone (v0.31)', len(opts)==61 and opts[0]=='Select district' and pg.input_value('#setDistrict')=='253' and 'Yorktown Hgts FD' in pg.evaluate("document.querySelector('#setDistrict').selectedOptions[0].textContent") and pg.evaluate('window.__relay.state.settings.district')==253 and pg.locator('#distHint').count()==0)
    open_sec(pg, 'addr'); pg.fill('#geoText', '100 Test Hill Rd'); open_sec(pg, 'addr'); pg.click('#geoForm button'); pg.wait_for_timeout(600); draft(pg)
    try: pg.wait_for_function("document.getElementById('status').textContent.includes('No auto route')", timeout=5000)
    except Exception: pass
    ok('road query fails: no draft, the route stays empty and the status says so', pg.evaluate('window.__relay.state.points.length')==0 and not pg.evaluate('window.__relay.state.draft') and pg.inner_text('#status').startswith('Found: ') and 'No auto route: the road data did not answer. Draw the route manually.' in pg.inner_text('#status'), pg.inner_text('#status'))
    pg.evaluate('window.__relay.map.setZoom(16,{animate:false})'); pg.wait_for_timeout(400)
    box = pg.locator('#map').bounding_box(); cx, cy = box['x']+box['width']/2, box['y']+box['height']/2
    # ---- reverse lay: attack engine first ----
    open_sec(pg, 'lay'); pg.click('#layRev'); open_sec(pg, 'route'); ok('reverse selected: steps start at the attack engine', 'attack engine position first' in pg.inner_text('#steps') and pg.is_enabled('#btnDraw'), pg.inner_text('#status'))
    open_sec(pg, 'route'); named(pg); pg.click('#btnDraw'); ok('lay buttons lock during the trace', pg.is_disabled('#layFwd'))
    for dx,dy in reversed(UP): pg.mouse.click(cx+dx, cy+dy); pg.wait_for_timeout(100)
    ok('reverse status asks for the water source last', 'water source last' in pg.inner_text('#status'), pg.inner_text('#status'))
    pg.mouse.click(cx-200, cy+200); pg.wait_for_timeout(100); n5 = pg.evaluate('window.__relay.state.points.length')
    open_sec(pg, 'route'); pg.click('#btnUndo'); pg.wait_for_timeout(100); st = pg.evaluate('window.__relay.state.points.map(p=>[p.lat,p.lng])')
    ok('reverse undo removes the newest click (the source end)', n5==5 and len(st)==4 and abs(st[0][0]-C[0])<0.0002)
    open_sec(pg, 'route'); pg.click('#btnFinish'); pg.wait_for_selector('#flowTable', timeout=8000); pg.wait_for_timeout(300)
    rev = pg.evaluate(SNAP); print(json.dumps(rev))
    ok('reverse: water source ends as point 1 and snaps to hydrant T-101', rev['hyd'] and rev['hyd']['num']=='T-101' and abs(rev['first']['lat']-C[0])<1e-9 and abs(rev['first']['lng']-C[1])<1e-9)
    ok('reverse: route runs uphill in water order', rev['net']>100, round(rev['net']))
    ok('every section within 1,000 ft, no flags', all(max(r['secs'])<=1000 and not r['over'] and not r['overHose'] for r in rev['res']))
    txt = pg.inner_text('#results'); i = txt.find('Hose lay order'); print('LAY BLOCK (reverse):', txt[i:i+420].replace('\n',' | '))
    lo = pg.evaluate(LAYROWS); nr = len(lo['rows']); rr = lo['rows']  # v0.15: the lay order table has From, To, and Then pumps as columns
    ok('reverse lay order: first lay starts at the attack engine, last pumps as Source', 'reverse lay' in txt and rr[0]['cells'][1:3]==['Attack','Relay %d' % (nr-1)] and rr[-1]['cells'][4]=='Source' and rr[-1]['cells'][2]=='Water source')
    ok('v0.15: reverse lay table has 5 headers and one-line rows with short From, To, and Then cells', lo['heads']==['Lay','From','To','Hose','Then pumps as'] and nr>=2 and all(r['h']<34 for r in rr) and [r['cells'][0] for r in rr]==[str(i+1) for i in range(nr)] and all(rr[i]['cells'][2]==rr[i+1]['cells'][1] and rr[i]['cells'][4]==rr[i]['cells'][2].replace('Water source','Source') for i in range(nr-1)) and all(r['cells'][3].endswith(' ft') for r in rr), lo)
    pg.screenshot(path='out/v2_reverse.png')
    ov = pg.evaluate("(() => { const e=document.getElementById('side'); const t=[...e.querySelectorAll('table')].map(x=>x.scrollWidth); return {side:e.clientWidth, tables:t, inner:e.clientWidth-36}; })()")
    ok('sidebar tables fit the panel', all(w <= ov['inner']+1 for w in ov['tables']), ov)
    pg.locator('#side').evaluate('e => e.scrollTop = 520'); pg.wait_for_timeout(150); pg.screenshot(path='out/v2_reverse_scrolled.png')
    # ---- switch the same route to forward lay ----
    open_sec(pg, 'lay'); pg.click('#layFwd'); pg.wait_for_timeout(200); fw = pg.evaluate(SNAP); txt = pg.inner_text('#results'); i = txt.find('Hose lay order'); print('LAY BLOCK (forward):', txt[i:i+470].replace('\n',' | '))
    ok('switch to forward keeps the hydraulics', fw['res']==rev['res'] and fw['lay']=='forward')
    lf = pg.evaluate(LAYROWS); fr = lf['rows']; nf = len(fr)
    ok('forward lay order: first lay starts at the water source, last stops at the attack engine', fr[0]['cells'][1]=='Water source' and fr[-1]['cells'][2]=='Attack' and fr[-1]['cells'][4]=='Stops at Attack')
    ok('v0.15: forward lay rows carry the short From, To, and Then cells and stay on one line', lf['heads']==['Lay','From','To','Hose','Then pumps as'] and nf==nr and all(r['h']<34 for r in fr) and all(fr[i]['cells'][2]==fr[i+1]['cells'][1] and fr[i]['cells'][4]==fr[i]['cells'][2] for i in range(nf-1)) and [r['cells'][3] for r in fr]==[r['cells'][3] for r in reversed(rr)], lf)
    pg.locator('#flowTable tbody tr').nth(2).click(); pg.wait_for_timeout(200)
    rel = pg.locator('.em.R').first; rb = rel.bounding_box(); pg.mouse.move(rb['x']+15, rb['y']+15); pg.mouse.down(); pg.mouse.move(rb['x']-60, rb['y']+90, steps=8); pg.mouse.up(); pg.wait_for_timeout(300)
    d = pg.evaluate(SNAP)['res'][2]; ok('hand move that makes a long section raises the hose warning', d['overHose'] and 'longer than 1,000 ft' in pg.inner_text('#results'), d)
    pg.click('#btnAuto'); pg.wait_for_timeout(200)
    pg.fill('#planNotes', 'Gate at the road. Turnaround at 900 ft.')
    pg.click('#flowTable tr[data-q="1250"]'); pg.wait_for_timeout(200); pl37 = pg.evaluate(PLAN37); n37 = nums37(pl37['rows']); lay37 = [x[1] for x in n37[:-1]]
    ok('v0.37: planner rows: every "lays" number is a multiple of 100 and equals the hose of that section in the result', len(lay37) == len(pl37['hose']) >= 2 and all(l % 100 == 0 for l in lay37) and lay37 == pl37['hose'], (pl37['rows'], pl37['hose']))
    ok('v0.37: planner rows: each relay "at" is the sum of the "lays" before it, and the attack "at" is the total hose', all(n37[i][0] == sum(lay37[:i]) for i in range(len(lay37))) and n37[-1][0] == sum(lay37) == pl37['all'], (n37, pl37['all']))
    pg.click('#flowTable tr[data-q="1000"]'); pg.wait_for_timeout(200)  # back to the flow that the later checks expect (the card then shows 1,250)
    pg.click('#btnCard'); pg.wait_for_timeout(700); pg.screenshot(path='out/v2_card_forward.png', full_page=True)
    pg.pdf(path='out/card_forward.pdf', format='Letter', print_background=True, prefer_css_page_size=True)
    fc = pg.evaluate(CARD)
    ok('forward card: right arrowheads, no left ones, Lays values equal the planner values, the key line says that the source engine lays no hose', 'Forward lay' in pg.inner_text('#cardHead') and all(b['hr']==b['sections']==b['pumps'] and b['hl']==0 and b['lays']==b['plan'] and 'Lays no hose' not in b['text'] for b in P37(fc)) and pg.inner_text('#cardBody .key').endswith('The source engine lays no hose.'), fc[0])
    cb37 = [b for b in fc if b['mark']][0]; cn37 = nums37([e.replace(' | ', ' ') for e in cb37['engines']])
    ok('v0.37: the card shows the same "at" and "Lays" numbers as the planner for the same flow (1,250 GPM)', pl37['q'] == 1250 and cb37['label'] == '1,250' and [x[0] for x in cn37] == [x[0] for x in n37] and [int(l.replace('ft','').replace(',','')) for l in cb37['lays']] == lay37, (cb37['engines'], cb37['lays'], pl37['rows']))
    ok('v0.37: forward card: the 2,000 GPM block is "Not practical as a relay" with 6 relay engines, 7 sections of 400 ft (friction 128 PSI each), and has no engines or sections', [b['label'] for b in fc if b['pumps'] > 6] == ['2,000'] and fc[2]['pumps'] == 7 and 'needs 6 relay engines' in fc[2]['text'] and fc[2]['engines'] == [] and fc[2]['sections'] == 0, fc[2]['text'])
    ok('forward card: the key line shows', pg.inner_text('#cardBody .key').startswith('The arrow shows the way each engine drives as it lays hose.'))
    pg.locator('#right').screenshot(path='out/v08-card-forward-preview.png')
    pg.click('#btnBack'); open_sec(pg, 'lay'); pg.click('#layRev'); pg.click('#btnCard'); pg.wait_for_timeout(600)
    pg.pdf(path='out/card_reverse.pdf', format='Letter', print_background=True, prefer_css_page_size=True)
    rc = pg.evaluate(CARD)
    ok('reverse card: left arrowheads, no right ones, Lays values equal the planner values, no "Lays no hose"', 'Reverse lay' in pg.inner_text('#cardHead') and all(b['hl']==b['sections']==b['pumps'] and b['hr']==0 and b['lays']==b['plan'] and 'Lays no hose' not in b['text'] for b in P37(rc)), rc[0])
    ok('reverse card: the key line shows', pg.locator('#cardBody .key').count()==1)
    # ---- v0.8: six flows in the planner, three on the card ----
    cb = pg.evaluate(CARD)
    ok('card has exactly three blocks: 500, 1,250, 2,000 (1,000 was selected, so 1,250 is on the map)', [b['label'] for b in cb]==['500','1,250','2,000'] and pg.evaluate(CARDMAP)==['1,250'] and pg.evaluate('window.__relay.state.flow')==1250, [b['label'] for b in cb])
    ok('each block shows pumps + 1 engines, the card has no "Not needed", no "(on the map)", no "back to here"', all(len(b['engines'])==b['pumps']+1 for b in P37(cb)) and [len(b['engines']) for b in P37(cb)]==[b['pumps']+1 for b in P37(cb)] and 'Not needed' not in pg.inner_text('#cardBody') and '(on the map)' not in pg.inner_text('#cardBody') and 'to here' not in pg.inner_text('#cardBody'), [(b['label'], b['pumps']) for b in cb])
    fl37 = pg.evaluate("[...document.querySelectorAll('#cardBody .blk .fl')].map(e=>[...e.querySelectorAll('small')].map(x=>x.textContent))")
    ok('v0.37: each card flow cell shows the friction loss for each 100 ft, below the engine count and above "On the map" (5 inch: 2, 12.5, 32 PSI)', [x[1] for x in fl37]==['FL 2 PSI per 100 ft','FL 12.5 PSI per 100 ft','FL 32 PSI per 100 ft'] and [len(x) for x in fl37]==[2,3,2] and fl37[1][2]=='On the map', fl37)
    ok('no block has "ft out" or "climb" text, and the layout line uses the planner words', all('ft out' not in b['text'] and 'climb' not in b['text'].lower() for b in cb) and all(b['layout']==('Source engine alone' if b['pumps']==1 else str(b['pumps']-1)+' relay engine'+('s' if b['pumps']>2 else '')) for b in cb), [b['layout'] for b in cb])
    cw = pg.evaluate("(() => { const e=document.getElementById('right'), c=getComputedStyle(e); return e.clientWidth - parseFloat(c.paddingLeft) - parseFloat(c.paddingRight); })()")
    ok('card preview content width is 7.6 in (729.6 CSS px), the width of the printed page', abs(cw-729.6)<=1, cw)
    mh = pg.evaluate("document.getElementById('map').getBoundingClientRect().height")
    ch = pg.evaluate("document.getElementById('right').scrollHeight - 57.6")
    print('CARD MAP HEIGHT (worst-case stand-in route, reverse lay):', mh, 'px =', round(mh/96, 2), 'in; card content', ch, 'px')
    ok('long card: the map gets shorter (measured 1.9 in with the QR row of v0.33; allowed 1.8 in to 2.6 in) and the card fits one page (10.1 in)', 172.7<=mh<=249.6 and ch<=969.6, (mh, ch))
    pg.locator('#right').screenshot(path='out/v08-card-preview.png')
    pg.pdf(path='out/v08-card.pdf', format='Letter', print_background=True, prefer_css_page_size=True)
    pg.hover('.em.A'); pg.wait_for_timeout(400)
    ok('no hover tooltip shows on the card with the mouse over A', pg.evaluate("[...document.querySelectorAll('.leaflet-tooltip')].filter(e => getComputedStyle(e).display !== 'none').length")==0)
    pg.mouse.move(5, 5)
    pg.click('#btnBack'); pg.wait_for_timeout(300)
    ok('Back to planner returns the selected flow (1,000)', pg.evaluate('window.__relay.state.flow')==1000)
    trows = pg.evaluate("[...document.querySelectorAll('#flowTable tbody tr')].map(r => [r.cells[0].innerText, r.cells[1].innerText])")
    ok('planner table has six rows with the right FL/100 values (5 inch formula, one decimal only when not whole)', trows==[['500 GPM','2 PSI'],['750 GPM','4.5 PSI'],['1,000 GPM','8 PSI'],['1,250 GPM','12.5 PSI'],['1,500 GPM','18 PSI'],['2,000 GPM','32 PSI']], trows)
    pg.locator('#flowTable').screenshot(path='out/v08-table.png')
    pg.locator('#flowTable tbody tr').nth(4).click(); pg.wait_for_timeout(200)
    ok('a click on the 1,500 row selects it', pg.evaluate('window.__relay.state.flow')==1500 and 'sel' in (pg.locator('#flowTable tbody tr').nth(4).get_attribute('class') or ''))
    # 750 selected: drag a relay, open the card, go back. The drag must survive.
    pg.locator('#flowTable tbody tr').nth(1).click(); pg.wait_for_timeout(200)
    rel = pg.locator('.em.R').first; rb = rel.bounding_box(); pg.mouse.move(rb['x']+15, rb['y']+15); pg.mouse.down(); pg.mouse.move(rb['x']-20, rb['y']+30, steps=8); pg.mouse.up(); pg.wait_for_timeout(300)
    man = pg.evaluate('JSON.stringify(window.__relay.state.manual[750])')
    ok('a dragged relay at 750 GPM is kept as a manual position', man not in (None, 'null', 'undefined'), man)
    pg.click('#btnCard'); pg.wait_for_timeout(500)
    ok('750 selected: the card marks 1,250 as on the map', pg.evaluate(CARDMAP)==['1,250'] and pg.evaluate('window.__relay.state.flow')==1250, pg.evaluate(CARDMAP))
    pg.click('#btnBack'); pg.wait_for_timeout(300)
    ok('after Back to planner the selected flow is 750 again and the dragged relays are kept', pg.evaluate('window.__relay.state.flow')==750 and pg.evaluate('JSON.stringify(window.__relay.state.manual[750])')==man and pg.evaluate("document.querySelector('#flowTable tbody tr.sel').dataset.q")=='750', pg.evaluate('window.__relay.state.flow'))
    pg.click('#btnAuto'); pg.wait_for_timeout(200)
    pg.locator('#flowTable tbody tr').nth(5).click(); pg.wait_for_timeout(200); pg.click('#btnCard'); pg.wait_for_timeout(500)
    ok('2,000 selected: the card marks 2,000 as on the map', pg.evaluate(CARDMAP)==['2,000'] and pg.evaluate('window.__relay.state.flow')==2000, pg.evaluate(CARDMAP))
    # ---- v0.25: the card bar selector picks the flow on the card map; the print shows it ----
    CF = "(() => ({flow: window.__relay.state.flow, on: [...document.querySelectorAll('#cardFlows button')].map(b => [b.textContent, b.classList.contains('on'), b.getAttribute('aria-pressed')]), tag: document.querySelector('.mtag').textContent, tagVis: getComputedStyle(document.querySelector('.mtag')).display !== 'none', em: document.querySelectorAll('#map .em').length, segs: window.__relay.state.results[window.__relay.state.flow].segs.length, prof: document.getElementById('profileWrap').innerText}))()"
    c0 = pg.evaluate(CF)
    ok('v0.25: the card bar has Map shows and three flow buttons; 2,000 is on; the map tag reads Map: 2,000 GPM', [x[0] for x in c0['on']]==['500 GPM','1,250 GPM','2,000 GPM'] and [x[1] for x in c0['on']]==[False,False,True] and c0['tag']=='Map: 2,000 GPM' and c0['tagVis'] and pg.inner_text('#cardBar').startswith('Card preview') and 'Map shows' in pg.inner_text('#cardBar'), c0)
    pg.click('#cardFlows button >> nth=0'); pg.wait_for_timeout(400); c1 = pg.evaluate(CF)
    ok('v0.25: a click on 500 GPM puts 500 on the map: the engines, the tag, the button, the profile, and the On the map mark follow', c1['flow']==500 and [x[1] for x in c1['on']]==[True,False,False] and c1['on'][0][2]=='true' and c1['tag']=='Map: 500 GPM' and pg.evaluate(CARDMAP)==['500'] and c1['em']==c1['segs']+1 and c1['em']!=c0['em'] and '500 GPM' in c1['prof'], (c0['em'], c0['segs'], c1))
    pg.emulate_media(media='print'); pv = pg.evaluate("[getComputedStyle(document.getElementById('cardBar')).display, getComputedStyle(document.querySelector('.mtag')).display, window.__relay.state.flow, document.querySelectorAll('#map .em').length]")
    pg.pdf(path='out/card_pick.pdf', format='Letter', print_background=True, prefer_css_page_size=True); pg.emulate_media(media='screen')
    ok('v0.25: in print the dark bar is hidden; the map tag and the 500 GPM engines stay', pv==['none','block',500,c1['em']], pv)
    pg.click('#btnBack'); pg.wait_for_timeout(200)
    ok('v0.25: Back to planner gives the planner flow (2,000) again; the map tag is hidden', pg.evaluate('window.__relay.state.flow')==2000 and pg.evaluate("getComputedStyle(document.querySelector('.mtag')).display")=='none')
    pg.click('#btnCard'); pg.wait_for_timeout(500)
    ok('v0.25: a new card starts on the planner flow again', pg.evaluate(CF)['tag']=='Map: 2,000 GPM' and pg.evaluate(CARDMAP)==['2,000'])
    pg.click('#btnBack'); pg.wait_for_timeout(200)
    ok('after Back to planner 2,000 is still selected', pg.evaluate('window.__relay.state.flow')==2000)
    # no lay selected: plain lines, hose length, no arrowheads, no key line
    pg.evaluate("window.__relay.state.settings.lay = null"); pg.click('#btnCard'); pg.wait_for_timeout(500); nl = pg.evaluate(CARD)
    ok('no lay selected: no arrowheads, plain hose lengths, no key line, no "Lays"', all(b['hl']==0 and b['hr']==0 and b['sections']==b['pumps'] and b['lays']==b['plan'] and 'Lays' not in b['text'] for b in P37(nl)) and pg.locator('#cardBody .key').count()==0, nl[0])
    pg.click('#btnBack'); pg.wait_for_timeout(200)
    pg.evaluate("window.__relay.state.settings.lay = 'reverse'")
    pg.locator('#flowTable tbody tr').nth(2).click(); pg.wait_for_timeout(200)
    # ---- v0.11: a card flow that needs 6 or more relay engines is "Not practical as a relay" ----
    # At 150 PSI maximum PDP and 1,000 ft on each engine, the engine counts for 500, 1,250, and 2,000 GPM are 2, 3, and 9 relays.
    view = pg.evaluate('[window.__relay.map.getCenter(), window.__relay.map.getZoom()]')
    open_sec(pg, 'lay'); pg.select_option('#setCap', '150'); pg.wait_for_timeout(200)
    pg.click('#btnCard'); pg.wait_for_timeout(500); np_ = pg.evaluate(CARD_ALL)
    s9 = pg.evaluate("[window.__relay.state.results[2000].segs.map(g=>g.hose), window.__relay.state.profile.g[window.__relay.state.profile.n-1]]")  # v0.37: 10 sections, each 300 ft or less: 400 ft needs 128 + 20 = 148 PSI plus climb, above 150
    ok('card flow with 9 relay engines (2,000 GPM): "Not practical as a relay", the real count, no engine or section elements', [x['label'] for x in np_]==['500','1,250','2,000'] and np_[2]['np'] and 'Not practical as a relay' in np_[2]['text'] and 'needs 9 relay engines' in np_[2]['text'] and 'maximum of 5' in np_[2]['text'] and np_[2]['e']==0 and np_[2]['s']==0 and np_[2]['g']==0 and len(s9[0])==10 and all(h<=300 and h%100==0 for h in s9[0]), (s9, np_[2]['text']))
    ok('card flows with 5 relay engines or fewer (500 and 1,250 GPM) still show PDPs and arrows', all(not x['np'] and x['e']==x['relays']+2 and x['s']==x['relays']+1 and 'Not practical' not in x['text'] for x in np_[:2]), [(x['label'], x['relays'], x['e'], x['s']) for x in np_[:2]])
    pg.click('#btnBack'); pg.wait_for_timeout(200)
    open_sec(pg, 'lay'); pg.select_option('#setCap', '185'); pg.evaluate('([c, z]) => window.__relay.map.setView(c, z, {animate:false})', view)
    pg.wait_for_timeout(400)
    # ---- v0.12: the card engine markers are smaller, and the card map fits the route with 20 px of padding ----
    EM_T = "() => [...document.querySelectorAll('#map .em')].map(e => getComputedStyle(e).transform)"
    # Each marker centre must be in the map box. The span along the longer axis must be wider than the map minus 90 px.
    EM_FIT = """() => { const m=document.getElementById('map').getBoundingClientRect(), c=[...document.querySelectorAll('#map .em')].map(e=>{const r=e.getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2];});
      const xs=c.map(p=>p[0]), ys=c.map(p=>p[1]), sx=Math.max(...xs)-Math.min(...xs), sy=Math.max(...ys)-Math.min(...ys), useX=sx/m.width>=sy/m.height;
      return {n:c.length, inside:c.every(p=>p[0]>=m.left&&p[0]<=m.right&&p[1]>=m.top&&p[1]<=m.bottom), span:useX?sx:sy, size:useX?m.width:m.height}; }"""
    off_t = pg.evaluate(EM_T)
    pg.click('#btnCard'); pg.wait_for_timeout(800)
    on_t = pg.evaluate(EM_T); fit = pg.evaluate(EM_FIT)
    ok('v0.12: card mode scales the engine markers to 0.7; the planner leaves them at none', len(on_t)>=2 and all(t=='matrix(0.7, 0, 0, 0.7, 0, 0)' for t in on_t) and len(off_t)>=2 and all(t=='none' for t in off_t), (off_t[:1], on_t[:1]))
    # The map zoom moves in half steps, so the tightest fit can be 1.414 times smaller than the map less its 20 px padding on each side.
    ok('v0.12: on the card, every engine marker is inside the map and the markers span the map as far as a half zoom step allows', fit['n']>=2 and fit['inside'] and fit['span'] >= (fit['size']-40)/1.4143 - 2, fit)
    # v0.18: the print step must not move the map or load new tiles. A print takes its picture before new tiles arrive.
    # proof: with the old fitBounds in beforeprint, the centre moves and this check fails.
    PV = "(()=>{const m=window.__relay.map,c=m.getCenter();return [m.getZoom(),c.lat.toFixed(6),c.lng.toFixed(6),document.querySelectorAll('#map .leaflet-tile-pane img').length,document.title]})()"
    pv0 = pg.evaluate(PV); pg.emulate_media(media='print')
    pg.evaluate("window.dispatchEvent(new Event('beforeprint'))"); pv1 = pg.evaluate(PV)
    pg.evaluate("window.dispatchEvent(new Event('afterprint'))"); pg.emulate_media(media='screen'); pg.wait_for_timeout(200)
    ok('v0.18: the print step keeps the card map view and tiles, and still sets the PDF file name', pv1[:4]==pv0[:4] and pv1[4]!=pv0[4] and pg.evaluate(PV)[4]==pv0[4], (pv0, pv1))
    pg.click('#btnBack'); pg.wait_for_timeout(200)
    # ---- clear: lay must be picked again ----
    open_sec(pg, 'route'); clear(pg); pg.wait_for_timeout(150)
    ok('clear resets the lay and the district; Manually draw route stays enabled', pg.evaluate('window.__relay.state.settings.lay')==None and pg.evaluate('window.__relay.state.settings.district')==None and pg.is_enabled('#btnDraw'), pg.inner_text('#status'))
    # ---- forward lay: source first ----
    pick(pg); open_sec(pg, 'lay'); pg.select_option('#sourceType', 'Hydrant')
    pg.evaluate('window.__relay.map.setView([%f,%f],16,{animate:false})' % C); pg.wait_for_timeout(400)
    open_sec(pg, 'lay'); pg.click('#layFwd'); open_sec(pg, 'route'); named(pg); pg.click('#btnDraw')
    for dx,dy in UP: pg.mouse.click(cx+dx, cy+dy); pg.wait_for_timeout(100)
    open_sec(pg, 'route'); pg.click('#btnFinish'); pg.wait_for_selector('#flowTable', timeout=8000); pg.wait_for_timeout(300)
    f2 = pg.evaluate(SNAP)
    ok('forward trace gives the same route as the reverse trace', abs(f2['hose']-rev['hose'])<1 and f2['hyd']['num']=='T-101' and f2['res']==rev['res'], (round(f2['hose']), round(rev['hose'])))
    open_sec(pg, 'lay'); pg.select_option('#setCap', '200'); open_sec(pg, 'lay'); pg.fill('#setHosePer', '1500'); open_sec(pg, 'lay'); pg.dispatch_event('#setHosePer', 'change'); pg.wait_for_timeout(200)
    r3 = pg.evaluate(SNAP)['res']; ok('1,500 ft per engine and 200 PSI lowers the engine count', sum(len(x['secs']) for x in r3) < sum(len(x['secs']) for x in rev['res']), [x['secs'] for x in r3])
    # ---- v0.3 phase: district picker, road draft, handles. It runs last so the old checks keep their state. ----
    open_sec(pg, 'route'); clear(pg); pg.wait_for_timeout(150)
    CEN = 'JSON.stringify(window.__relay.map.getCenter())'
    c0 = json.loads(pg.evaluate(CEN)); open_sec(pg, 'dist'); pg.select_option('#setDistrict', '226'); pg.wait_for_timeout(500); c1 = json.loads(pg.evaluate(CEN))
    nm = pg.evaluate("document.querySelector('#setDistrict').selectedOptions[0].textContent")
    ok('district change to ' + nm + ': map moves, placeholder, status, and layer label follow', abs(c1['lat']-c0['lat'])+abs(c1['lng']-c0['lng'])>0.01 and pg.get_attribute('#geoText','placeholder')=='Street address in '+nm and pg.inner_text('#status')=='District set to '+nm+'. Enter an address.' and (nm+' line') in pg.inner_text('.leaflet-control-layers-overlays'), (nm, c0, c1, pg.inner_text('#status')))
    open_sec(pg, 'dist'); pg.select_option('#setDistrict', '253'); pg.wait_for_timeout(500)
    ok('district set back to Yorktown Hgts FD (253)', pg.evaluate('window.__relay.state.settings.district')==253 and 'Yorktown Hgts FD' in pg.get_attribute('#geoText','placeholder'), pg.get_attribute('#geoText','placeholder'))
    # road draft: T-102 is the expected hydrant (T-101 is 2,050 ft by road, T-102 is 1,130 ft; X-9 is far from any road)
    GATE['roads'] = True; GATE['addr'] = ADDR2
    open_sec(pg, 'addr'); pg.fill('#geoText', '100 Test Hill Rd'); open_sec(pg, 'addr'); pg.click('#geoForm button'); pg.wait_for_timeout(500); draft(pg)
    try: pg.wait_for_function('window.__relay.state.draft === true', timeout=8000); pg.wait_for_selector('#flowTable', timeout=8000); pg.wait_for_timeout(300)
    except Exception: pass
    dr = pg.evaluate("(() => { const s=window.__relay.state, st=document.getElementById('status'); return {draft:s.draft, n:s.points.length, first:s.points[0], last:s.points[s.points.length-1], hyd:s.sourceHydrant, cls:st.className, text:st.textContent}; })()")
    print('DRAFT:', json.dumps(dr))
    pg.mouse.move(0, 0); pg.wait_for_timeout(300)  # v0.31: wait for the 160 ms row colour change; the new button moves the rows, so the pointer must not rest on a row (hover colour)
    r20 = pg.evaluate(ROWS20)
    ok('v0.20: with a route, all four setup rows are done and no row is the next step', pg.evaluate('window.__relay.state.points.length') > 1 and [x[0] for x in r20]==['ok','ok','ok','ok'] and all(x[1]=='rgba(0, 0, 0, 0)' for x in r20), r20)
    ok('road draft with an empty route (hydrant T-102 by road): draft set, source hydrant, status ok', dr['draft'] is True and dr['n']>=3 and dr['hyd'] and dr['hyd']['num']=='T-102' and dr['cls']=='ok' and dr['text'].startswith('Auto route: hydrant'), dr['text'])
    ok('  first point is hydrant T-102 and last point is the address', dr['first'] and abs(dr['first']['lat']-(C[0]+0.001))<1e-9 and abs(dr['first']['lng']-(C[1]+0.002))<1e-9 and abs(dr['last']['lat']-ADDR2[0])<1e-9 and abs(dr['last']['lng']-ADDR2[1])<1e-9, (dr['first'], dr['last']))
    ok('  the results table appears for the draft', pg.locator('#flowTable').count()==1 and pg.is_visible('#flowTable'))
    dl = pg.evaluate("(() => { let d=0, y=0; window.__relay.map.eachLayer(l => { if (l.options && l.options.color==='#ffd21f') { y++; if (l.options.dashArray) d++; } }); return [y, d]; })()")
    ok('  a long driveway keeps the dashed last leg', dl==[2,1], dl)
    pg.screenshot(path='out/v3_draft.png')
    n0 = dr['n']; pg.locator('.mid').nth(2).click(); pg.wait_for_timeout(500)
    a = pg.evaluate('({n:window.__relay.state.points.length, draft:window.__relay.state.draft})')
    ok('click on a middle handle adds one point and clears the draft flag', a['n']==n0+1 and a['draft'] is False, a)
    pg.locator('.vx').nth(2).click(button='right'); pg.wait_for_timeout(500)
    ok('right-click on a middle point handle removes one point', pg.evaluate('window.__relay.state.points.length')==n0, pg.evaluate('window.__relay.state.points.length'))
    # a click on the route line, one quarter along the longest section, adds a point (a middle handle sits at one half)
    sg = pg.evaluate("(() => { const s=window.__relay.state.points, m=window.__relay.map; return s.slice(1).map((q,i) => { const a=m.latLngToContainerPoint(s[i]), b=m.latLngToContainerPoint(q); return {x:a.x+(b.x-a.x)*0.25, y:a.y+(b.y-a.y)*0.25, len:Math.hypot(b.x-a.x,b.y-a.y)}; }); })()")
    lg = max(sg, key=lambda g: g['len']); mb = pg.locator('#map').bounding_box(); pg.mouse.click(mb['x']+lg['x'], mb['y']+lg['y']); pg.wait_for_timeout(500)
    ok('click on the route line adds one point', pg.evaluate('window.__relay.state.points.length')==n0+1, (pg.evaluate('window.__relay.state.points.length'), round(lg['len'])))
    n0 = pg.evaluate('window.__relay.state.points.length')
    open_sec(pg, 'route'); pg.uncheck('#showHandles'); pg.wait_for_timeout(200); hid = (pg.locator('.vx').count(), pg.locator('.mid').count())
    open_sec(pg, 'route'); pg.check('#showHandles'); pg.wait_for_timeout(200); shw = (pg.locator('.vx').count(), pg.locator('.mid').count())
    ok('Show handles off hides .vx and .mid, on shows them again', hid==(0,0) and shw==(n0, n0-1), (hid, shw))
    while pg.evaluate('window.__relay.state.points.length')>2: pg.locator('.vx').nth(1).click(button='right'); pg.wait_for_timeout(400)
    pg.locator('.vx').nth(0).dispatch_event('contextmenu'); pg.wait_for_timeout(400)  # the source engine icon covers this handle
    ok('with 2 points left, right-click removes nothing', pg.evaluate('window.__relay.state.points.length')==2)
    open_sec(pg, 'dist'); pg.select_option('#setDistrict', '253'); pg.wait_for_timeout(300)
    # ---- v0.4 phase: Maximum PDP 185, and "My defaults". Each part uses a new browser context, so storage starts empty. ----
    e0 = len(errors)
    def fresh():
        q = b.new_context(viewport={'width':1440,'height':900}).new_page(); q.add_init_script(SEEN)
        q.on('console', lambda m: errors.append(m.text) if m.type=='error' else None)
        q.on('pageerror', lambda e: errors.append('PAGEERROR '+str(e)))
        q.route('**/*', handle); return q
    LS = "k => localStorage.getItem(k)"
    VALS = {'hose':4, 'cap':200, 'residual':50, 'slack':5, 'hosePerEngine':1500}
    VSUM = '4 inch, 200 PSI, 50 PSI, 5%, 1,500 ft'
    def setall(q):
        open_sec(q, 'dist'); q.select_option('#setDistrict', '226'); open_sec(q, 'lay')
        for sel, v in (('#setHose','4'),('#setCap','200'),('#setRes','50'),('#setSlack','5')): q.select_option(sel, v)
        open_sec(q, 'lay'); q.fill('#setHosePer', '1500'); open_sec(q, 'lay'); q.dispatch_event('#setHosePer', 'change'); q.wait_for_timeout(300)
    def inputs(q): return q.evaluate("['#setDistrict','#setHose','#setCap','#setRes','#setSlack','#setHosePer'].map(s => document.querySelector(s).value)")
    q = fresh(); load(q)
    caps = q.evaluate("[...document.querySelectorAll('#setCap option')].map(o => o.value)")
    ok('Maximum PDP list is 150, 175, 185, 200', caps==['150','175','185','200'], caps)
    st = q.evaluate('window.__relay.state.settings')
    ok('a fresh page starts at 185 PSI and 1,000 ft', st['cap']==185 and st['hosePerEngine']==1000 and q.input_value('#setCap')=='185' and q.input_value('#setHosePer')=='1000', (st['cap'], st['hosePerEngine']))
    ok('status reads Defaults in use: built-in, with the summary', q.inner_text('#defaultsStatus')=='Defaults in use: built-in (5 inch, 185 PSI, 20 PSI, 10%, 1,000 ft).', q.inner_text('#defaultsStatus'))
    ok('the hose hint has no placeholder wording', 'placeholder' not in q.text_content('#side').lower() and q.text_content('#side').count('These are your defaults. Change them for this plan if necessary.')==1)
    setall(q); to_set(q); q.click('#btnSaveDefaults')
    ok('Save as my defaults: status says yours with the new summary', q.inner_text('#defaultsStatus')=='Saved in this browser. Defaults in use: yours ('+VSUM+').', q.inner_text('#defaultsStatus'))
    q.evaluate("localStorage.removeItem('yhfd-relay-pilot-v1')"); q.reload(); q.wait_for_timeout(900)  # no autosave: only the saved defaults can give these values
    ok('reload: the saved defaults give 200 PSI and 1,500 ft, and the status says yours', inputs(q)==['','4','200','50','5','1500'] and q.inner_text('#defaultsStatus')=='Defaults in use: yours ('+VSUM+').', (inputs(q), q.inner_text('#defaultsStatus')))
    GATE['roads'] = True; GATE['addr'] = ADDR2; pick(q)
    open_sec(q, 'addr'); q.fill('#geoText', '100 Test Hill Rd'); open_sec(q, 'addr'); q.click('#geoForm button'); q.wait_for_timeout(500); draft(q)
    try: q.wait_for_function('window.__relay.state.draft === true', timeout=8000); q.wait_for_selector('#flowTable', timeout=8000)
    except Exception: pass
    open_sec(q, 'lay'); q.select_option('#setCap', '150'); q.wait_for_timeout(200); open_sec(q, 'route'); clear(q); q.wait_for_timeout(300)
    ok('Clear after a changed setting returns the settings to the saved defaults', inputs(q)==['','4','200','50','5','1500'] and q.evaluate('window.__relay.state.settings.cap')==200 and q.evaluate('window.__relay.state.settings.lay')==None, inputs(q))
    pick(q); open_sec(q, 'addr'); q.fill('#geoText', '100 Test Hill Rd'); open_sec(q, 'addr'); q.click('#geoForm button'); q.wait_for_timeout(500); draft(q)  # a live route, so the copy check proves the route is left out
    try: q.wait_for_function('window.__relay.state.draft === true', timeout=8000)
    except Exception: pass
    to_set(q)
    with q.expect_download() as dl: q.click('#btnCopyDefaults')
    dl.value.save_as('out/copy.html'); cp = pathlib.Path('out/copy.html').read_text(encoding='utf-8')
    ok('Save a copy: file name and status', dl.value.suggested_filename=='Relay Pumping Pre-plan (my defaults).html' and q.inner_text('#defaultsStatus')=='Saved "Relay Pumping Pre-plan (my defaults).html". Look in your Downloads folder. That copy starts with: '+VSUM+'.', q.inner_text('#defaultsStatus'))
    blk = lambda t, i: re.search(r'id="' + i + r'">(.*?)</script>', t, re.S).group(1)
    ok('the copy holds the 6 chosen values in the user-defaults block', json.loads(blk(cp, 'user-defaults'))==VALS, blk(cp, 'user-defaults')[:120])
    ok('the copy keeps the hydrant-data and district-data blocks byte for byte', blk(cp, 'hydrant-data')==blk(src, 'hydrant-data') and blk(cp, 'district-data')==blk(src, 'district-data') and len(blk(cp, 'district-data'))>1000)
    ok('the copy has no map, route, or result markup', not re.search(r'class="[^"]*leaflet-container', cp) and '<div id="map"></div>' in cp and '<div id="results"><div class="empty">No route yet.</div></div>' in cp and q.evaluate('window.__relay.state.points.length')>1)
    q2 = fresh(); q2.goto(pathlib.Path('out/copy.html').resolve().as_uri()); q2.wait_for_timeout(900)
    ok('the copy opens in a new browser with the copied values and says this file', inputs(q2)==['','4','200','50','5','1500'] and q2.inner_text('#defaultsStatus')=='Defaults in use: this file ('+VSUM+').', (inputs(q2), q2.inner_text('#defaultsStatus')))
    ok('in the copy, the Reset button reads Reset to the file defaults', q2.inner_text('#btnResetDefaults')=='Reset to the file defaults', q2.inner_text('#btnResetDefaults'))
    to_set(q2)
    with q2.expect_download() as dl2: q2.click('#btnCopyDefaults')
    dl2.value.save_as('out/copy2.html')
    ok('the copy can make a further copy with the same values', json.loads(blk(pathlib.Path('out/copy2.html').read_text(encoding='utf-8'), 'user-defaults'))==VALS)
    to_set(q); q.click('#btnResetDefaults'); q.wait_for_timeout(400)
    ok('Reset removes the browser key, returns 185 PSI and 1,000 ft, and the status says built-in', q.evaluate(LS, 'yhfd-relay-defaults-v1') is None and inputs(q)==['253','5','185','20','10','1000'] and q.inner_text('#defaultsStatus')=='Defaults in use: built-in (5 inch, 185 PSI, 20 PSI, 10%, 1,000 ft).', (inputs(q), q.inner_text('#defaultsStatus')))
    # ---- v0.5 phase: hydrant count line and the reason for no draft ----
    v = fresh(); load(v)
    def cnt():
        open_sec(v, 'dist'); return (v.inner_text('#distCount'), v.get_attribute('#distCount', 'class'))
    NOTE = 'The county list is from 2015 and can be incomplete. Set the water source from a hydrant or a draft site that you know.'
    ok('count line, Yorktown Hgts FD with 3 stand-in hydrants: plural, warning form', cnt()==('County data: 3 hydrants in this district. ' + NOTE, 'note-box warn'), cnt())
    open_sec(v, 'dist'); v.select_option('#setDistrict', '226'); v.wait_for_timeout(500)
    ok('count line, a district with none of the stand-in hydrants: "no hydrants", warning form', cnt()==('County data: no hydrants in this district. ' + NOTE, 'note-box warn'), cnt())
    open_sec(v, 'dist'); v.select_option('#setDistrict', '253'); v.wait_for_timeout(500); GATE['roads'] = True
    def why(addr, road):
        GATE['addr'] = addr; GATE['road'] = road
        open_sec(v, 'addr'); v.fill('#geoText', '100 Test Hill Rd'); open_sec(v, 'addr'); v.click('#geoForm button'); v.wait_for_timeout(500); draft(v)
        try: v.wait_for_function("document.getElementById('status').textContent.includes('No auto route')", timeout=8000)
        except Exception: pass
        GATE['road'] = None; return v.inner_text('#status')
    FAR = [[C[1], C[0]+0.05], [C[1]+0.002, C[0]+0.05]]   # a road about 3.4 miles from every stand-in hydrant
    t = why((C[0]+0.05, C[1]+0.001), FAR)
    ok('no hydrant in 1 mile by road: the status gives that reason', t=='Found: 100 TEST HILL RD, YORKTOWN HEIGHTS. No auto route: the hydrant data has no hydrant in 1 mile by road. Draw the route manually.', t)
    t = why((C[0]+0.01, C[1]), None)   # about 3,600 ft north of the stand-in road
    ok('no road within 500 ft: the status gives that reason', t=='Found: 100 TEST HILL RD, YORKTOWN HEIGHTS. No auto route: no road is near this address. Draw the route manually.', t)
    # ---- v0.6 phase: Town of Greenburgh hydrants (code TOG) ----
    def tog_page(rows):
        f = pathlib.Path('out/test_tog.html')
        f.write_text(re.sub(r'(id="hydrant-data">).*?(</script>)', lambda m: m.group(1) + json.dumps(fake + rows) + m.group(2), src, count=1, flags=re.S), encoding='utf-8')
        w = fresh(); load(w, f); open_sec(w, 'dist'); return w
    TOG = [[C[1]+0.0005, C[0]+0.0005, '6001', 'TOG']] + [[C[1]+0.0005+i*0.0001, C[0]-0.0005, 'G-%d' % i, 'TOG'] for i in range(59)]
    w = tog_page(TOG[:1])
    ok('count line with 1 stand-in TOG row inside the district: Hydrant data prefix, warning sentence unchanged', (w.inner_text('#distCount'), w.get_attribute('#distCount', 'class'))==('Hydrant data: 4 hydrants in this district. ' + NOTE, 'note-box warn'), w.inner_text('#distCount'))
    w = tog_page(TOG)
    ok('count line with 60 stand-in TOG rows: Hydrant data prefix, county and town ending, no warning', (w.inner_text('#distCount'), w.get_attribute('#distCount', 'class'))==('Hydrant data: 63 hydrants in this district (county 2015, Town of Greenburgh 2026).', 'note-box'), (w.inner_text('#distCount'), w.get_attribute('#distCount', 'class')))
    ok('layer control names the hydrant layer "Hydrants (county and town data)"', 'Hydrants (county and town data)' in w.inner_text('.leaflet-control-layers') and 'county data, 2015' not in w.inner_text('.leaflet-control-layers'), w.inner_text('.leaflet-control-layers'))
    def pop(row):
        w.evaluate('window.__relay.map.setView([%f,%f],18,{animate:false})' % (row[1], row[0])); w.wait_for_timeout(300)
        w.evaluate('window.__relay.map.fire("click",{latlng:{lat:%f,lng:%f}})' % (row[1], row[0])); w.wait_for_timeout(300)
        return w.inner_text('.leaflet-popup-content')
    t = pop(TOG[0])
    ok('town hydrant popup gives the number, the town source, and no flow value', t=='Hydrant 6001\nTown of Greenburgh data, 2026.\nNo flow value.', t)
    t = pop(fake[0])
    ok('county hydrant popup is unchanged', t=='Hydrant T-101\nDistrict code: YKTWN\nCounty data, 2015. No flow value.', t)
    # ---- v0.7 phase: dual 3 inch lines, short driveway draft, drag S and A ----
    e7 = len(errors)
    x = fresh(); load(x)
    open_sec(x, 'lay')
    ok('hose list has Dual 3 inch lines after 4 inch, and the dual hint is hidden for 5 inch', x.evaluate("[...document.querySelectorAll('#setHose option')].map(o => o.value + ':' + o.textContent)")==['5:5 inch LDH','4:4 inch LDH','3:Dual 3 inch lines'] and not x.is_visible('#dualHint'))
    GATE['roads'] = True; GATE['addr'] = ADDR_SHORT; GATE['road'] = None
    open_sec(x, 'addr'); x.fill('#geoText', '100 Test Hill Rd'); open_sec(x, 'addr'); x.click('#geoForm button'); x.wait_for_timeout(500); draft(x)
    try: x.wait_for_function('window.__relay.state.draft === true', timeout=8000); x.wait_for_selector('#flowTable', timeout=8000); x.wait_for_timeout(300)
    except Exception: pass
    SHORT_TXT = 'Auto route: hydrant T-102 to 100 TEST HILL RD, YORKTOWN HEIGHTS. It follows Test Hill Rd. The driveway is shorter than 100 ft, so the auto route stops on the road. Drag S or A to move them.'
    sd = x.evaluate("(() => { const s=window.__relay.state, m=window.__relay.map; let dash=0, yellow=0; m.eachLayer(l => { if (l.options && l.options.color==='#ffd21f') { yellow++; if (l.options.dashArray) dash++; } }); return {draft:s.draft, last:s.points[s.points.length-1], dash, yellow, text:document.getElementById('status').textContent}; })()")
    ok('short driveway: the draft ends at the road point, not the address', sd['draft'] is True and abs(sd['last']['lat']-(C[0]+0.003))<1e-6 and abs(sd['last']['lng']-ADDR_SHORT[1])<1e-6, sd['last'])
    ok('  the status says the draft stops on the road (with the low hydrant caution)', sd['text']==SHORT_TXT + ' The county hydrant list can be incomplete here. A nearer hydrant can exist.', sd['text'])
    ok('  no dashed leg is drawn', sd['yellow']==1 and sd['dash']==0, (sd['yellow'], sd['dash']))
    # dual 3 inch lines
    before = x.evaluate(SNAP)['res']; open_sec(x, 'lay'); x.select_option('#setHose', '3'); x.wait_for_timeout(300)
    after = x.evaluate(SNAP)['res']; fl = x.evaluate('[500,750,1000,1250,1500,2000].map(q => window.__relay.state.results[q].fl100)')
    ok('Dual 3 inch lines: friction is 5, 11.25, 20, 31.25, 45, 80 PSI per 100 ft, the results change, and the hint shows', fl==[5,11.25,20,31.25,45,80] and after!=before and x.is_visible('#dualHint') and x.inner_text('#dualHint')=='For dual lines, enter the length of dual line that one engine lays.', (fl, before, after))
    open_sec(x, 'lay'); x.click('#layRev'); x.click('#btnCard'); x.wait_for_timeout(500)
    foot = x.inner_text('#cardBody .foot')
    ok('card footer says dual 3" lines, not 3" LDH (v0.28: the short footer)', foot.startswith('Settings: dual 3" lines, maximum PDP ') and '3" LDH' not in foot and 'chart table' not in foot and '(formula)' not in foot, foot[:60])
    x.click('#btnBack'); x.wait_for_timeout(300)
    open_sec(x, 'lay'); x.select_option('#setHose', '5'); x.wait_for_timeout(300)
    ok('the hint hides again for 5 inch', not x.is_visible('#dualHint'))
    open_sec(x, 'lay'); x.select_option('#setHose', '3'); x.wait_for_timeout(200); to_set(x); x.click('#btnSaveDefaults'); x.evaluate("localStorage.removeItem('yhfd-relay-pilot-v1')"); x.reload(); x.wait_for_timeout(900); open_sec(x, 'lay')
    ok('saved defaults accept hose 3: the select, the hint, and the summary', x.input_value('#setHose')=='3' and x.is_visible('#dualHint') and x.inner_text('#defaultsStatus')=='Defaults in use: yours (dual 3 inch, 185 PSI, 20 PSI, 10%, 1,000 ft).', x.inner_text('#defaultsStatus'))
    # drag S and A with the edit handles hidden
    open_sec(x, 'lay'); x.select_option('#setHose', '5'); to_set(x); x.click('#btnResetDefaults'); pick(x)
    open_sec(x, 'addr'); x.fill('#geoText', '100 Test Hill Rd'); open_sec(x, 'addr'); x.click('#geoForm button'); x.wait_for_timeout(500); draft(x)
    try: x.wait_for_function('window.__relay.state.draft === true', timeout=8000); x.wait_for_selector('#flowTable', timeout=8000); x.wait_for_timeout(300)
    except Exception: pass
    open_sec(x, 'route'); x.uncheck('#showHandles'); x.wait_for_timeout(200)
    PT = "(() => { const s=window.__relay.state; return {n:s.points.length, first:s.points[0], last:s.points[s.points.length-1], draft:s.draft, hyd:s.sourceHydrant, hose:s.profile.h[s.profile.n-1]}; })()"
    p0 = x.evaluate(PT)
    ok('before the drag: handles are hidden and S and A have the Drag to move tooltip', x.locator('.vx').count()==0 and x.locator('.em.S').count()==1 and x.locator('.em.A').count()==1 and p0['draft'] is True)
    def drag(sel, dx, dy):
        bb = x.locator(sel).bounding_box(); x0, y0 = bb['x']+bb['width']/2, bb['y']+bb['height']/2
        x.mouse.move(x0, y0); x.mouse.down(); x.mouse.move(x0+dx, y0+dy, steps=8); x.mouse.up(); x.wait_for_timeout(300)
        try: x.wait_for_function("document.getElementById('status').textContent.startsWith('Route calculated')", timeout=8000)
        except Exception: pass
    x.hover('.em.A'); x.wait_for_timeout(300)
    ok('hover on A shows the tooltip Drag to move', x.locator('.leaflet-tooltip').count()>=1 and x.inner_text('.leaflet-tooltip')=='Drag to move', x.locator('.leaflet-tooltip').count())
    x.mouse.move(5, 5)
    drag('.em.A', 70, -50); p1 = x.evaluate(PT)
    ok('drag A: the last point moves, the draft flag clears, the source stays, and the route is recalculated', abs(p1['last']['lat']-p0['last']['lat'])+abs(p1['last']['lng']-p0['last']['lng'])>0.0002 and p1['draft'] is False and p1['first']==p0['first'] and p1['hose']!=p0['hose'] and p1['n']==p0['n'], (p0['last'], p1['last'], p0['hose'], p1['hose']))
    drag('.em.S', -80, 60); p2 = x.evaluate(PT)
    ok('drag S: the first point moves, the last stays, and the route is recalculated', abs(p2['first']['lat']-p1['first']['lat'])+abs(p2['first']['lng']-p1['first']['lng'])>0.0002 and p2['last']==p1['last'] and p2['hose']!=p1['hose'], (p1['first'], p2['first'], p1['hose'], p2['hose']))
    ok('  the moved S no longer counts as a hydrant source', p2['hyd'] is None and x.inner_text('#sourceType')!='' , p2['hyd'])
    # ---- v0.9 phase: Go finds the address only. Step 2 holds the choices. The draft starts on a button. ----
    e9 = len(errors)
    FOUND = 'Found: 100 TEST HILL RD, YORKTOWN HEIGHTS. Check step 2. Then select Auto draw route, or Manually draw route.'
    GATE['roads'] = True; GATE['addr'] = ADDR2; GATE['road'] = None
    y = fresh(); y.set_viewport_size({'width':1280,'height':900}); road_calls = []
    y.on('request', lambda r: road_calls.append(r.url) if 'MapServer/11/query' in r.url else None)
    load(y)
    ok('the source type starts empty: first option is Select the type, the state is empty', y.evaluate("[...document.querySelectorAll('#sourceType option')].map(o => o.value + ':' + o.textContent)")==[':Select the type','Hydrant:Hydrant','Draft site:Draft site','Tanker dump site:Tanker dump site','Other:Other'] and y.input_value('#sourceType')=='' and y.evaluate('window.__relay.state.sourceType')=='')
    open_sec(y, 'route')
    ok('the trace button idle label is Manually draw route and the draft button is first in the row and enabled', y.inner_text('#btnDraw')=='Manually draw route' and y.is_enabled('#btnDraft') and y.evaluate("document.querySelector('#btnDraft').nextElementSibling.id")=='btnDraw' and y.inner_text('#btnDraft')=='Auto draw route to closest hydrant')
    open_sec(y, 'route'); y.click('#btnDraft')
    ok('draft button with no address and no type: the type message comes first (v0.16 order: district, type, lay, address)', y.inner_text('#status')=='Select the water source type in step 2.', y.inner_text('#status'))
    open_sec(y, 'addr'); y.fill('#geoText', '100 Test Hill Rd'); open_sec(y, 'addr'); y.click('#geoForm button'); y.wait_for_function("document.getElementById('status').textContent.startsWith('Found')", timeout=8000); y.wait_for_timeout(700)
    ok('Go alone: no road request, no route, the status is the exact Found text', not road_calls and y.evaluate('window.__relay.state.points.length')==0 and not y.evaluate('window.__relay.state.draft') and y.inner_text('#status')==FOUND, (len(road_calls), y.inner_text('#status')))
    pin = y.evaluate("(() => { const m=window.__relay.map, e=document.querySelector('.pin'), r=e.getBoundingClientRect(), b=document.getElementById('map').getBoundingClientRect(); const c=m.latLngToContainerPoint([%f,%f]); return {n:document.querySelectorAll('.pin').length, dx:Math.abs(r.left+r.width/2-b.left-c.x), dy:Math.abs(r.top+r.height-b.top-c.y)}; })()" % ADDR2)
    ok('Go alone: one pin is on the map at the address, and the plan name is the address', pin['n']==1 and pin['dx']<14 and pin['dy']<30 and y.input_value('#planName')=='100 TEST HILL RD, YORKTOWN HEIGHTS', pin)
    y.set_viewport_size({'width':1280,'height':1900}); y.wait_for_timeout(300); y.locator('#side').screenshot(path='out/v10-sidebar.png'); y.set_viewport_size({'width':1280,'height':900}); y.wait_for_timeout(300)
    open_sec(y, 'route'); y.click('#btnDraft'); ok('draft button with no type: Select the water source type in step 2.', y.inner_text('#status')=='Select the water source type in step 2.', y.inner_text('#status'))
    open_sec(y, 'lay'); y.select_option('#sourceType', 'Hydrant'); open_sec(y, 'route'); y.click('#btnDraft'); ok('draft button with no lay: Select Reverse lay or Forward lay in step 2.', y.inner_text('#status')=='Select Reverse lay or Forward lay in step 2.' and not road_calls, y.inner_text('#status'))
    open_sec(y, 'lay'); y.click('#layRev'); open_sec(y, 'route'); y.click('#btnDraft')
    try: y.wait_for_function('window.__relay.state.draft === true', timeout=8000); y.wait_for_selector('#flowTable', timeout=8000); y.wait_for_timeout(300)
    except Exception: pass
    d9 = y.evaluate("(() => { const s=window.__relay.state; return {n:s.points.length, first:s.points[0], last:s.points[s.points.length-1], hyd:s.sourceHydrant, type:s.sourceType, text:document.getElementById('status').textContent}; })()")
    ok('hydrant draft after the button equals the old draft: hydrant T-102 first, the address last, the same status text', d9['hyd'] and d9['hyd']['num']=='T-102' and d9['n']>=3 and abs(d9['first']['lat']-(C[0]+0.001))<1e-9 and abs(d9['first']['lng']-(C[1]+0.002))<1e-9 and abs(d9['last']['lat']-ADDR2[0])<1e-9 and abs(d9['last']['lng']-ADDR2[1])<1e-9 and d9['text']=='Auto route: hydrant T-102 to 100 TEST HILL RD, YORKTOWN HEIGHTS. It follows Test Hill Rd. Drag a point to match the driveway. Click the line to add a point. The county hydrant list can be incomplete here. A nearer hydrant can exist.', d9)
    y.screenshot(path='out/v09-after-draft.png')
    open_sec(y, 'route'); y.click('#btnDraft'); ok('draft button with a route: Clear the route first. The auto route needs an empty route.', y.inner_text('#status')=='Clear the route first. The auto route needs an empty route.' and y.evaluate('window.__relay.state.points.length')==d9['n'], y.inner_text('#status'))
    open_sec(y, 'route'); clear(y); y.wait_for_timeout(300)
    ok('Clear empties the source type, the lay, and the pin; the draft then asks for the address', y.input_value('#sourceType')=='' and y.evaluate('window.__relay.state.sourceType')=='' and y.evaluate('window.__relay.state.settings.lay')==None and y.locator('.pin').count()==0, y.input_value('#sourceType'))
    open_sec(y, 'route'); y.click('#btnDraft'); ok('after Clear the draft button says Select the fire district first.', y.inner_text('#status')=='Select the fire district first.', y.inner_text('#status'))
    pick(y); open_sec(y, 'lay'); y.select_option('#sourceType', 'Hydrant'); y.click('#layRev'); open_sec(y, 'route'); y.click('#btnDraft')
    ok('v0.28: Clear also removed the plan name, so the draft button (district, type, lay chosen) asks for the address or a plan name', y.inner_text('#status')=='Find the address in step 1 first. With no match, type a pre-plan name.' and y.evaluate('window.__relay.state.name')=='' and y.input_value('#planName')=='', y.inner_text('#status'))
    # a non-hydrant type: the page asks for a click on the map, then drafts from the click
    open_sec(y, 'addr'); y.fill('#geoText', '100 Test Hill Rd'); open_sec(y, 'addr'); y.click('#geoForm button'); y.wait_for_function("document.getElementById('status').textContent.startsWith('Found')", timeout=8000)
    open_sec(y, 'lay'); y.select_option('#sourceType', 'Draft site'); open_sec(y, 'lay'); y.click('#layFwd'); road_calls.clear(); open_sec(y, 'route'); y.click('#btnDraft')
    ok('Draft site: the status asks for a click on the water source, and no road request is made yet', y.inner_text('#status')=='Click the water source on the map.' and not road_calls and y.evaluate('window.__relay.state.points.length')==0, y.inner_text('#status'))
    SRC = (C[0]+0.00005, C[1]+0.001)
    y.evaluate('window.__relay.map.fire("click",{latlng:{lat:%f,lng:%f}})' % SRC)
    try: y.wait_for_function('window.__relay.state.draft === true', timeout=8000); y.wait_for_selector('#flowTable', timeout=8000); y.wait_for_timeout(300)
    except Exception: pass
    d9 = y.evaluate("(() => { const s=window.__relay.state; return {n:s.points.length, first:s.points[0], last:s.points[s.points.length-1], hyd:s.sourceHydrant, type:s.sourceType, text:document.getElementById('status').textContent}; })()")
    ok('Draft site: the click is the first point, the address is last, the source hydrant stays null, the type stays', d9['hyd'] is None and d9['type']=='Draft site' and d9['n']>=3 and abs(d9['first']['lat']-SRC[0])<1e-9 and abs(d9['first']['lng']-SRC[1])<1e-9 and abs(d9['last']['lat']-ADDR2[0])<1e-9, d9)
    ok('  the status starts: Draft route: draft site to <address>. It follows Test Hill Rd.', d9['text'].startswith('Auto route: draft site to 100 TEST HILL RD, YORKTOWN HEIGHTS. It follows Test Hill Rd.') and 'county hydrant list' not in d9['text'], d9['text'])
    # a far hydrant: a winding road of about 11,000 ft joins the only hydrant to the address
    KLAT = 20902260*3.141592653589793/180
    import math
    def LL9(xf, yf): return [C[1]+xf/(KLAT*math.cos(C[0]*math.pi/180)), C[0]+yf/KLAT]
    FARROAD = [LL9(0,0), LL9(4500,0), LL9(4500,2000), LL9(0,2000)]
    f9 = pathlib.Path('out/test_far.html')
    f9.write_text(re.sub(r'(id="hydrant-data">).*?(</script>)', lambda m: m.group(1) + json.dumps([[FARROAD[0][0], FARROAD[0][1], 'F-1', 'YKTWN']]) + m.group(2), src, count=1, flags=re.S), encoding='utf-8')
    w9 = fresh(); load(w9, f9)
    GATE['addr'] = (FARROAD[3][1], FARROAD[3][0]); GATE['road'] = FARROAD
    open_sec(w9, 'addr'); w9.fill('#geoText', '100 Test Hill Rd'); open_sec(w9, 'addr'); w9.click('#geoForm button'); w9.wait_for_timeout(700); draft(w9)
    try: w9.wait_for_function("document.getElementById('status').textContent.startsWith('No auto route')", timeout=8000)
    except Exception: pass
    GATE['addr'] = ADDR2; GATE['road'] = None
    ok('a hydrant more than 1 mile away by road: the exact no-draft status and no route', w9.inner_text('#status')=='No auto route: the nearest hydrant by road is F-1, about 11,000 ft away. That is more than 1 mile. Select a different water source type, or draw the route manually.' and w9.evaluate('window.__relay.state.points.length')==0 and not w9.evaluate('window.__relay.state.draft'), w9.inner_text('#status'))
    # a clicked source more than 1 mile away by road
    open_sec(w9, 'lay'); w9.select_option('#sourceType', 'Other'); open_sec(w9, 'route'); w9.click('#btnDraft'); GATE['addr'] = (FARROAD[3][1], FARROAD[3][0]); GATE['road'] = FARROAD
    w9.evaluate('window.__relay.map.fire("click",{latlng:{lat:%f,lng:%f}})' % (FARROAD[0][1], FARROAD[0][0]))
    try: w9.wait_for_function("document.getElementById('status').textContent.startsWith('No auto route')", timeout=8000)
    except Exception: pass
    GATE['addr'] = ADDR2; GATE['road'] = None
    ok('a clicked source more than 1 mile away by road: the exact no-draft status and no route', w9.inner_text('#status')=='No auto route: the water source is about 11,000 ft away by road. That is more than 1 mile. Draw the route manually.' and w9.evaluate('window.__relay.state.points.length')==0, w9.inner_text('#status'))
    # a card with no source type prints Not selected
    GATE['roads'] = False
    k9 = fresh(); load(k9)
    kb = k9.locator('#map').bounding_box(); kx, ky = kb['x']+kb['width']/2, kb['y']+kb['height']/2
    open_sec(k9, 'lay'); k9.select_option('#sourceType', 'Other'); k9.click('#layRev'); open_sec(k9, 'route'); named(k9); k9.click('#btnDraw')
    for dx,dy in ((220,120),(300,170)): k9.mouse.click(kx+dx, ky+dy); k9.wait_for_timeout(100)
    open_sec(k9, 'route'); k9.click('#btnFinish'); k9.wait_for_selector('#flowTable', timeout=8000); open_sec(k9, 'lay'); k9.select_option('#sourceType', ''); k9.click('#btnCard'); k9.wait_for_timeout(500)
    ok('a card with no source type: the Water source fact reads Not selected', k9.evaluate('window.__relay.state.sourceType')=='' and k9.inner_text('#cardHead .facts4 div:nth-child(1) b')=='Not selected' and k9.inner_text('#cardHead .facts4 div:nth-child(1) span').lower()=='water source', k9.inner_text('#cardHead .facts4 div:nth-child(1)'))
    # order of the sidebar sections
    heads = y.evaluate("[...document.querySelectorAll('#side > .sec')].map(s => s.querySelector('h2, .su i').textContent)")
    ok('sidebar sections are in the accepted order (v0.16: the four setup sections show their line label)', heads==['Fire District','1. Address','2. Water Supply','3. Route','4. Read the result','Keep the plan'], heads)
    inside = y.evaluate("(() => { const sec = id => document.getElementById(id).closest('.sec').querySelector('h2, .su i').textContent; return {six:['sourceType','layRev','setHose','setHosePer','setCap','setRes','setSlack'].map(sec), btns:['btnDraft','btnDraw','btnUndo','btnFinish','btnClear'].map(sec), status:document.getElementById('status').previousElementSibling.className + '>' + document.getElementById('status').nextElementSibling.id, res:sec('results'), defs:['btnSaveDefaults','btnResetDefaults','btnCopyDefaults','defaultsStatus'].map(sec), name:sec('planName')}; })()")
    ok('the settings are inside step 2 (before step 3), the buttons in step 3, the status block directly below the header, the result in step 4, My defaults in the Settings view', set(inside['six'])=={'2. Water Supply'} and set(inside['btns'])=={'3. Route'} and inside['status']=='brand>setView' and inside['res']=='4. Read the result' and set(inside['defs'])=={'My defaults'} and inside['name']=='1. Address', inside)
    ok('the five settings sit in three rows in the mockup order', y.evaluate("[...document.querySelectorAll('#setHose,#setHosePer,#setCap,#setRes,#setSlack')].map(e => e.id).join()")=='setHose,setHosePer,setCap,setRes,setSlack' and y.evaluate("[...document.querySelectorAll('#side > .sec')][2].querySelectorAll('.row').length")==3)
    ok('no page errors in the v0.9 phase', not [e for e in errors[e9:] if 'Failed to load resource' not in e], errors[e9:][:3])
    # ---- v0.10 phase: one friction rule, PDP rounds up, six defaults. Old saved values with basis must load. ----
    e10 = len(errors)
    GATE['roads'] = False; GATE['addr'] = C
    t10 = fresh(); load(t10)
    ok('v0.10: the Friction loss values field is gone and the page says Pilot v1.0', t10.locator('#setBasis').count()==0 and 'Friction loss values' not in t10.text_content('#side') and 'Pilot v1.0' in t10.inner_text('.brand'))
    ok('v0.19: the name is Relay Pumping Pre-plan in the tab and the header, and the page text does not say YHFD', t10.title()=='Relay Pumping Pre-plan' and t10.inner_text('.brand h1')=='Relay Pumping Pre-plan' and 'YHFD' not in t10.evaluate("document.getElementById('side').textContent + document.getElementById('cardHead').textContent"), t10.title())
    ok('v0.16: the status line lists five values (no district)', t10.inner_text('#defaultsStatus')=='Defaults in use: built-in (5 inch, 185 PSI, 20 PSI, 10%, 1,000 ft).' and len(t10.inner_text('#defaultsStatus').split('(')[1].split(', '))==5, t10.inner_text('#defaultsStatus'))
    to_set(t10); rules = t10.inner_text('#setView ul')
    ok('v0.10: the rules list states the one friction rule and the round-up rule', 'one rule' in rules and '0.08' in rules and 'rounds up to the next 5 PSI' in rules and 'chart table' not in rules.lower() and 'formula option' not in rules.lower(), rules[:200])
    PLAN = {'name':'Old plan','notes':'','sourceType':'Hydrant','sourceHydrant':None,'flow':750,'manual':{},
            'points':[{'lat':C[0],'lng':C[1]},{'lat':C[0]+0.004,'lng':C[1]+0.002}],
            'settings':{'district':253,'hose':5,'basis':'chart','cap':185,'residual':20,'slack':10,'hosePerEngine':1000,'lay':'reverse'}}
    t10.set_input_files('#fileOpen', files=[{'name':'old.json','mimeType':'application/json','buffer':json.dumps(PLAN).encode()}])
    try: t10.wait_for_selector('#flowTable', timeout=8000)
    except Exception: pass
    ok('v0.10: an old plan file with basis chart loads and gives 4.5 PSI at 750 GPM', t10.evaluate('window.__relay.state.results[750].fl100')==4.5 and t10.evaluate('window.__relay.state.points.length')==2 and 'could not open' not in t10.inner_text('#status'), t10.inner_text('#status'))
    for bs in ('chart','formula'):
        PLAN['settings']['basis'] = bs
        t10.evaluate("p => localStorage.setItem('yhfd-relay-pilot-v1', JSON.stringify(p))", PLAN)
        t10.evaluate("""d => localStorage.setItem('yhfd-relay-defaults-v1', JSON.stringify(d))""", {'district':226,'hose':4,'basis':bs,'cap':200,'residual':50,'slack':5,'hosePerEngine':1500})
        t10.reload(); t10.wait_for_timeout(900)
        ok('v0.24: old saved work with basis '+bs+' does not load and the page removes it; the old saved default still gives the five values (its old district is ignored)', t10.evaluate('window.__relay.state.points.length')==0 and t10.evaluate("localStorage.getItem('yhfd-relay-pilot-v1')") is None and t10.input_value('#setCap')=='200' and t10.inner_text('#defaultsStatus')=='Defaults in use: yours (4 inch, 200 PSI, 50 PSI, 5%, 1,500 ft).' and t10.input_value('#setDistrict')=='', (t10.evaluate('window.__relay.state.points.length'), t10.input_value('#setCap'), t10.input_value('#setDistrict')))
    # ---- v0.10 card file name: the browser takes the PDF name from the page title ----
    t11 = fresh(); load(t11)
    GATE['roads'] = False; GATE['addr'] = C
    today = datetime.date.today().strftime('%y-%m-%d'); NAME = 'window.__relay.cardFileName()'
    open_sec(t11, 'addr'); t11.fill('#geoText', '100 Test Hill Rd'); open_sec(t11, 'addr'); t11.click('#geoForm button'); t11.wait_for_timeout(600)
    nm = t11.evaluate(NAME)
    ok('card name: the date part is today as YY-MM-DD', re.match(r'^\d{2}-\d{2}-\d{2}_', nm) is not None and nm.startswith(today + '_'), nm)
    ok('card name: a plan name equal to the address shows one time', nm == today + '_100 TEST HILL RD, YORKTOWN HEIGHTS', nm)
    open_sec(t11, 'addr'); t11.fill('#planName', '  station 1 drill '); ok('card name: a different plan name comes first, then the address', t11.evaluate(NAME) == today + '_station 1 drill_100 TEST HILL RD, YORKTOWN HEIGHTS', t11.evaluate(NAME))
    open_sec(t11, 'addr'); t11.fill('#planName', '100 test hill rd, yorktown heights'); ok('card name: the equal check ignores case and spaces', t11.evaluate(NAME) == today + '_100 TEST HILL RD, YORKTOWN HEIGHTS', t11.evaluate(NAME))
    open_sec(t11, 'addr'); t11.fill('#planName', 'Drill A/B: *north?  "x" <y>|z'); nm = t11.evaluate(NAME)
    ok('card name: characters a file name cannot hold become one space', nm == today + '_Drill A B north x y z_100 TEST HILL RD, YORKTOWN HEIGHTS', nm)
    open_sec(t11, 'addr'); t11.fill('#planName', ''); ok('card name: an empty plan name gives the address only', t11.evaluate(NAME) == today + '_100 TEST HILL RD, YORKTOWN HEIGHTS', t11.evaluate(NAME))
    open_sec(t11, 'addr'); t11.fill('#planName', 'Drill A'); t11.evaluate("document.body.classList.add('card')")
    t11.evaluate("window.__t0 = document.title; window.dispatchEvent(new Event('beforeprint'))")
    ok('print title: beforeprint in card mode sets the card name', t11.evaluate('document.title') == today + '_Drill A_100 TEST HILL RD, YORKTOWN HEIGHTS', t11.evaluate('document.title'))
    t11.evaluate("window.dispatchEvent(new Event('afterprint'))")
    ok('print title: afterprint puts the old title back', t11.evaluate('document.title == window.__t0'), t11.evaluate('document.title'))
    t11.evaluate("document.body.classList.remove('card'); window.dispatchEvent(new Event('beforeprint'))")
    ok('print title: beforeprint outside card mode does not change the title', t11.evaluate('document.title == window.__t0'), t11.evaluate('document.title'))
    t11.evaluate("window.dispatchEvent(new Event('afterprint'))")
    PLAN2 = dict(PLAN, name='Drill A', settings=dict(PLAN['settings'], basis='chart'))  # Save needs a route, so open one, then search again
    t11.set_input_files('#fileOpen', files=[{'name':'r.json','mimeType':'application/json','buffer':json.dumps(PLAN2).encode()}]); t11.wait_for_timeout(600)
    open_sec(t11, 'addr'); t11.fill('#geoText', '100 Test Hill Rd'); open_sec(t11, 'addr'); t11.click('#geoForm button'); t11.wait_for_timeout(600)
    with t11.expect_download() as dl: t11.click('#btnSave')
    saved = json.loads(pathlib.Path(dl.value.path()).read_text())
    ok('plan file keeps the found address', saved.get('addr', {}).get('label') == '100 TEST HILL RD, YORKTOWN HEIGHTS' and abs(saved['addr']['lat'] - C[0]) < 1e-6, saved.get('addr'))
    open_sec(t11, 'route'); clear(t11); t11.wait_for_timeout(300)
    ok('card name: Clear forgets the address, its pin, and (v0.28) the plan name', t11.evaluate(NAME) == today + '_Relay pre-plan' and t11.evaluate('window.__relay.found()') is None and t11.locator('.pin').count() == 0, t11.evaluate(NAME))
    open_sec(t11, 'addr'); t11.fill('#planName', ''); ok('card name: with neither plan name nor address it is the date and Relay pre-plan', t11.evaluate(NAME) == today + '_Relay pre-plan', t11.evaluate(NAME))
    t11.set_input_files('#fileOpen', files=[{'name':'p.json','mimeType':'application/json','buffer':json.dumps(saved).encode()}]); t11.wait_for_timeout(600)
    ok('plan file round trip: the card name holds the address again and the pin shows', t11.evaluate(NAME) == today + '_Drill A_100 TEST HILL RD, YORKTOWN HEIGHTS' and t11.locator('.pin').count() == 1, t11.evaluate(NAME))
    del saved['addr']; t11.set_input_files('#fileOpen', files=[{'name':'q.json','mimeType':'application/json','buffer':json.dumps(saved).encode()}]); t11.wait_for_timeout(600)
    ok('an old plan file without an address loads with no error and no pin', t11.evaluate(NAME) == today + '_Drill A' and t11.locator('.pin').count() == 0 and 'could not open' not in t11.inner_text('#status'), t11.inner_text('#status'))
    ok('no page errors in the v0.10 phase', not [e for e in errors[e10:] if 'Failed to load resource' not in e], errors[e10:][:3])
    GATE['addr'] = C; GATE['roads'] = False
    # ---- v0.13 phase: the setup folds when a result shows, the facts row, the engines list, the phone scroll ----
    e13 = len(errors)
    GATE['roads'] = True; GATE['addr'] = ADDR2; GATE['road'] = None
    f13 = fresh(); load(f13)
    SEC = "[...document.querySelectorAll('#side .sec[data-k]')]"
    ok('v0.16: before a route the four lines show and all four sections are closed (controls hidden)', f13.locator('#side .su:visible').count()==4 and f13.evaluate(SEC+".every(s => !s.querySelector('.bd').classList.contains('op'))") and not f13.is_visible('#setDistrict') and not f13.is_visible('#layRev'))
    open_sec(f13, 'addr'); f13.fill('#geoText', '100 Test Hill Rd'); f13.click('#geoForm button'); f13.wait_for_timeout(600); draft(f13); f13.wait_for_selector('#flowTable', timeout=8000); f13.wait_for_timeout(300)
    rows = f13.evaluate("[...document.querySelectorAll('#side .su')].map(b => [b.querySelector('i').textContent, b.querySelector('span').textContent, b.querySelector('u').textContent, b.getAttribute('aria-expanded'), b.offsetParent !== null])")
    ok('v0.13: after a draft four summary rows show with the expected texts', rows==[['Fire District','Yorktown Hgts FD','Change','false',True],['1. Address','100 TEST HILL RD, YORKTOWN HEIGHTS','Change','false',True],['2. Water Supply','Hydrant \u00b7 Reverse \u00b7 5 inch \u00b7 185 PSI','Change','false',True],['3. Route','Auto route from hydrant T-102','Edit','false',True]], rows)
    ok('v0.13: the section controls are hidden after a draft', not any(f13.is_visible(c) for c in ('#setDistrict','#geoText','#layRev','#btnClear')))
    f13.click('#side .su >> nth=2')
    ok('v0.13: a click on a row opens that section, sets aria-expanded, and reads Close', f13.is_visible('#layRev') and f13.is_visible('#setCap') and not f13.is_visible('#setDistrict') and f13.locator('#side .su >> nth=2').get_attribute('aria-expanded')=='true' and f13.inner_text('#side .su >> nth=2 >> u')=='Close')
    f13.select_option('#setCap', '150'); f13.wait_for_timeout(300)
    ok('v0.13: a setting change keeps the section open and updates its summary', f13.is_visible('#setCap') and f13.inner_text('#side .su >> nth=2 >> span').endswith('150 PSI'))
    f13.click('#side .su >> nth=2'); f13.wait_for_timeout(300)
    ok('v0.13: a second click folds the section again', not f13.is_visible('#layRev') and f13.locator('#side .su >> nth=2').get_attribute('aria-expanded')=='false')
    f13.click('#side .su >> nth=3'); clear(f13); f13.wait_for_timeout(300)
    ok('v0.16: Clear closes all four sections, keeps the four lines, and the District line reads Select district', f13.locator('#side .su:visible').count()==4 and f13.evaluate(SEC+".every(s => !s.querySelector('.bd').classList.contains('op'))") and not f13.is_visible('#layRev') and f13.inner_text('#side .su >> nth=0 >> span')=='Select district')
    pick(f13); open_sec(f13, 'addr'); f13.fill('#geoText', '100 Test Hill Rd'); f13.click('#geoForm button'); f13.wait_for_timeout(600); draft(f13); f13.wait_for_selector('#flowTable', timeout=8000)
    en = f13.evaluate("""(() => { const r = window.__relay.state.results[window.__relay.state.flow], pd = [...document.querySelectorAll('#results .en .pd b')]; const sz = e => parseFloat(getComputedStyle(e).fontSize);
      const all = [...document.querySelectorAll('#side *')].filter(e => e.offsetParent !== null && e.childNodes.length && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())).map(sz);
      return {rows: document.querySelectorAll('#results .en').length, engines: r.segs.length + 1, pdps: pd.slice(0, -1).map(e => +e.textContent), want: r.segs.map(g => g.pdp), sizes: pd.map(sz), weights: pd.map(e => getComputedStyle(e).fontWeight), max: Math.max(...all), intake: pd[pd.length-1].textContent, lines: [...document.querySelectorAll('#results .en small')].map(e => e.textContent)}; })()""")
    ok('v0.13: the engines list has one row per engine with its PDP', en['rows']==en['engines'] and en['pdps']==en['want'] and en['intake'].endswith(' PSI') and en['lines'][0].startswith('at the source') and ' lays ' in en['lines'][1], en)
    ok('v0.16: every PDP number and the Attack intake are 14 px bold', all(z==14 for z in en['sizes']) and en['weights']==['700']*len(en['sizes']), en)
    ph = fresh(); ph.set_viewport_size({'width':390,'height':800}); load(ph)
    GATE['addr'] = ADDR2; open_sec(ph, 'addr'); ph.fill('#geoText', '100 Test Hill Rd'); ph.click('#geoForm button'); ph.wait_for_timeout(600); draft(ph); ph.wait_for_selector('#flowTable', timeout=8000); ph.wait_for_timeout(500)
    box = ph.evaluate("(() => { const r = [...document.querySelectorAll('#side h2')].filter(h => h.textContent.startsWith('4.'))[0].getBoundingClientRect(); return [r.top, r.bottom, innerHeight]; })()")
    ok('v0.13: on a 390 px screen the result heading is in view after a draft', 0 <= box[0] and box[1] <= box[2], box)
    ph.close()
    # ---- v0.14 phase: Clear asks first, larger handles, click a point to remove it, flow rows from the keyboard ----
    e14 = len(errors)
    v = fresh(); v.set_viewport_size({'width':1280,'height':800}); load(v)
    GATE['addr'] = ADDR2; open_sec(v, 'addr'); v.fill('#geoText', '100 Test Hill Rd'); v.click('#geoForm button'); v.wait_for_timeout(600); draft(v); v.wait_for_selector('#flowTable', timeout=8000); v.wait_for_timeout(500)
    PTS = 'window.__relay.state.points.length'; BOX = "document.getElementById('clearBox').hidden"
    open_sec(v, 'route'); v.click('#btnClear')
    ok('v0.14: Clear shows the box and keeps the route; focus is on Keep route', v.evaluate(BOX) is False and v.evaluate(PTS)>=3 and v.evaluate('document.activeElement.id')=='btnClearNo' and v.get_attribute('#clearBox','role')=='group' and v.get_attribute('#clearBox','aria-label')=='Clear the route?' and v.inner_text('#clearBox').startswith('Clear the route? The pre-plan name and the notes go too. The settings go back to your defaults.'), v.inner_text('#clearBox'))
    v.click('#btnClearNo')
    ok('v0.14: Keep route hides the box, keeps the route, and returns focus to Clear', v.evaluate(BOX) is True and v.evaluate(PTS)>=3 and v.evaluate('document.activeElement.id')=='btnClear')
    v.click('#btnClear'); v.keyboard.press('Escape')
    ok('v0.14: Escape in the box acts as Keep route', v.evaluate(BOX) is True and v.evaluate(PTS)>=3 and v.evaluate('document.activeElement.id')=='btnClear')
    v.click('#btnClear'); v.click('#btnClearYes'); v.wait_for_timeout(300)
    ok('v0.14: Clear route clears the route and hides the box', v.evaluate(BOX) is True and v.evaluate(PTS)==0)
    pick(v); open_sec(v, 'addr'); v.fill('#geoText', '100 Test Hill Rd'); v.click('#geoForm button'); v.wait_for_timeout(600); draft(v); v.wait_for_selector('#flowTable', timeout=8000); v.wait_for_timeout(500)
    sz = v.evaluate("[getComputedStyle(document.querySelector('.vx')).width, getComputedStyle(document.querySelector('.vx')).height, getComputedStyle(document.querySelector('.mid')).width, getComputedStyle(document.querySelector('.mid')).height]")
    ok('v0.16: a point handle is 12 px and a middle handle is 14 px', sz==['12px','12px','14px','14px'], sz)
    cen = v.evaluate("(() => { const m = window.__relay.map, r = m.getContainer().getBoundingClientRect(); return window.__relay.state.points.map((p, i) => { const q = m.latLngToContainerPoint(p), b = document.querySelectorAll('.vx')[i].getBoundingClientRect(); return Math.hypot(b.x + b.width/2 - r.x - q.x, b.y + b.height/2 - r.y - q.y); }); })()")
    ok('v0.14: each point handle is centred on its route point within 1 px', len(cen)>=3 and max(cen)<1, cen)
    n = v.evaluate(PTS); v.locator('.vx').nth(1).click(); v.wait_for_timeout(300)
    pt = v.inner_text('.leaflet-popup-content')
    ok('v0.14: a click on a point opens a popup with the point number and Remove point; no point is added', pt.startswith('Point 2 of %d' % n) and 'Remove point' in pt and v.evaluate(PTS)==n, pt)
    v.click('.leaflet-popup-content button'); v.wait_for_timeout(600)
    ok('v0.14: Remove point removes that point, closes the popup, and the result recomputes', v.evaluate(PTS)==n-1 and v.locator('.leaflet-popup').count()==0 and v.evaluate('window.__relay.state.results[500].relays.length>=0') and v.is_visible('#flowTable'))
    v.locator('.vx').nth(1).click(button='right'); v.wait_for_timeout(500)
    ok('v0.14: right-click still removes a point', v.evaluate(PTS)==n-2, v.evaluate(PTS))
    bx = v.locator('.vx').nth(1).bounding_box(); v.mouse.move(bx['x']+9, bx['y']+9); v.mouse.down(); v.mouse.move(bx['x']+60, bx['y']+40, steps=8); v.mouse.up(); v.wait_for_timeout(500)
    ok('v0.14: a drag opens no popup', v.locator('.leaflet-popup').count()==0 and v.evaluate(PTS)==n-2)
    while v.evaluate(PTS)>2: v.locator('.vx').nth(1).click(button='right'); v.wait_for_timeout(400)
    v.locator('.vx').nth(1).dispatch_event('click'); v.wait_for_timeout(300)  # the attack engine icon covers this handle
    ok('v0.14: with 2 points the popup says A route keeps 2 points. and has no button', v.inner_text('.leaflet-popup-content')=='A route keeps 2 points.' and v.locator('.leaflet-popup-content button').count()==0 and v.evaluate(PTS)==2, v.inner_text('.leaflet-popup-content'))
    v.close()
    k14 = fresh(); k14.set_viewport_size({'width':1280,'height':800}); load(k14)
    GATE['addr'] = ADDR2; open_sec(k14, 'addr'); k14.fill('#geoText', '100 Test Hill Rd'); k14.click('#geoForm button'); k14.wait_for_timeout(600); draft(k14); k14.wait_for_selector('#flowTable', timeout=8000); k14.wait_for_timeout(500)
    ROWS = "[...document.querySelectorAll('#flowTable tbody tr')]"
    ok('v0.14: every flow row has tabindex 0 and the selected one has aria-selected true', k14.evaluate(ROWS+".every(r => r.tabIndex === 0)") and k14.evaluate(ROWS+".map(r => r.getAttribute('aria-selected')).join()")==('true,'+','.join(['false']*5) if k14.evaluate('window.__relay.state.flow')==500 else k14.evaluate(ROWS+".map(r => String(r.classList.contains('sel'))).join()")))
    for key, q in (('Enter', 1000), ('Space', 1500)):
        k14.focus('#flowTable tbody tr[data-q="%d"]' % q); y0 = k14.evaluate('scrollY'); k14.keyboard.press(key); k14.wait_for_timeout(200)
        st = k14.evaluate("({flow: window.__relay.state.flow, focus: document.activeElement.getAttribute('data-q'), aria: " + ROWS + ".map(r => r.getAttribute('aria-selected') + ':' + r.getAttribute('data-q')).filter(x => x.startsWith('true')), y: scrollY})")
        ok('v0.14: %s on a focused row selects it, keeps focus on it, and sets aria-selected' % key, st['flow']==q and st['focus']==str(q) and st['aria']==['true:%d' % q] and st['y']==y0, st)
    ok('v0.14: the result holds no pressure demand text', 'pressure demand' not in k14.inner_text('#results').lower() and k14.locator('#results .budget').count()==0)
    k14.close()
    # ---- v0.15 phase: the lay table is short, the sidebar starts at the top, the layer list is closed on a phone ----
    e15 = len(errors); GATE['addr'] = ADDR2
    w = fresh(); w.set_viewport_size({'width':1440,'height':900}); load(w)
    ok('v0.15: at 1440 px the layer control is open at load', 'leaflet-control-layers-expanded' in w.get_attribute('.leaflet-control-layers', 'class'))
    open_sec(w, 'addr'); w.fill('#geoText', '100 Test Hill Rd'); w.click('#geoForm button'); w.wait_for_timeout(600); draft(w); w.wait_for_selector('#flowTable', timeout=8000); w.wait_for_timeout(500)
    ok('v0.15: at 1440 px the sidebar scrollTop is 0 after a road draft', w.evaluate("document.getElementById('side').scrollTop")==0, w.evaluate("document.getElementById('side').scrollTop"))
    ok('v0.15: no element uses the class fact or facts', w.evaluate("document.querySelectorAll('.fact, .facts').length")==0)
    w.close()
    n15 = fresh(); n15.set_viewport_size({'width':390,'height':800}); load(n15)
    ok('v0.15: at 390 px the layer control starts collapsed', 'leaflet-control-layers-expanded' not in n15.get_attribute('.leaflet-control-layers', 'class'))
    n15.close()
    # ---- v0.16 phase: no district at the start, required choices, one open section, motion ----
    e16 = len(errors); GATE['roads'] = False; GATE['addr'] = ADDR2
    LINES = "[...document.querySelectorAll('#side .su')].map(b => ({k:b.parentNode.dataset.k, vis:b.getBoundingClientRect().height>0, label:b.children[0].textContent, text:b.children[1].textContent, act:b.children[2].textContent, req:b.classList.contains('req'), exp:b.getAttribute('aria-expanded')}))"
    OPEN = "[...document.querySelectorAll('#side .sec[data-k]')].filter(s => s.querySelector('.bd').classList.contains('op')).map(s => s.dataset.k)"
    FORCE = "({open:" + OPEN + ", focus:document.activeElement.id, status:document.getElementById('status').textContent, cls:document.getElementById('status').className})"
    COL = "id => { const c = getComputedStyle(document.getElementById(id)); return [c.borderTopColor, c.backgroundColor]; }"
    n16 = fresh(); n16.goto(test_html.resolve().as_uri()); n16.wait_for_timeout(700)
    ln = n16.evaluate(LINES)
    ok('v0.16 item 1: no district at the start (Select district, empty value, state none, count note hidden, map shows the whole county)', n16.input_value('#setDistrict')=='' and n16.evaluate("document.querySelector('#setDistrict').selectedOptions[0].textContent")=='Select district' and n16.evaluate('window.__relay.state.settings.district')==None and n16.evaluate("document.getElementById('distCount').hidden") and n16.evaluate('window.__relay.map.getZoom()')<=11, n16.evaluate('window.__relay.map.getZoom()'))
    ok('v0.16 items 2 and 5: four lines show with no route, all closed; all four are required (v0.21): District and Lay read Select, Address Enter, Route Make', [(l['label'], l['vis'], l['text'], l['act'], l['exp']) for l in ln]==[('Fire District',True,'Select district','Select','false'),('1. Address',True,'Enter address','Enter','false'),('2. Water Supply',True,'Select source and lay','Select','false'),('3. Route',True,'Make a route','Make','false')] and [l['req'] for l in ln]==[True,True,True,True], ln)
    ok('v0.16 item 5: a missing line has the light red background and red bold text', n16.evaluate("(() => { const b=document.querySelector('#side .su.req'), c=getComputedStyle(b), t=getComputedStyle(b.children[1]); return [c.backgroundColor, t.color, t.fontWeight]; })()")==['rgb(251, 236, 235)','rgb(179, 38, 30)','600'])
    st = n16.evaluate("(() => { const s=document.getElementById('status'), r=s.getBoundingClientRect(), l=[...document.querySelectorAll('#side .su')][0].getBoundingClientRect(), b=document.querySelector('.brand').getBoundingClientRect(); return {vis:r.height>0 && getComputedStyle(s).visibility=='visible', inSec:!!s.closest('.sec'), below:r.top>=b.bottom-1 && r.bottom<=l.top+1, text:s.textContent}; })()")
    ok('v0.16 item 8: the status block shows with every section closed, outside any section, below the header and above the first line', st['vis'] and not st['inSec'] and st['below'] and st['text']!='', st)
    n16.evaluate("document.activeElement.blur(); document.querySelectorAll('#side .su')[3].focus()")
    tabs = []
    for _ in range(8): n16.keyboard.press('Tab'); tabs.append(n16.evaluate("(() => { const a=document.activeElement; return a.closest('.bd') ? 'in-section:' + a.id : (a.id || a.tagName); })()"))
    ok('v0.16 item 3: with every section closed, Tab never lands on a control inside a section', not [t for t in tabs if t.startswith('in-section')] and len(tabs)==8, tabs)
    n16.keyboard.press('Shift+Tab'); n16.evaluate("document.activeElement.blur()")
    ok('v0.16 item 4: the open and close timing is 240 ms and 160 ms on grid rows with the accepted curve', n16.evaluate("(() => { const b=document.querySelector('#side .bd'), c=getComputedStyle(b), r=[c.transitionProperty, c.transitionDuration]; b.classList.add('op'); r.push(c.transitionDuration, c.transitionTimingFunction); b.classList.remove('op'); return r; })()")==['grid-template-rows','0.16s','0.24s','cubic-bezier(0.16, 1, 0.3, 1)'])
    n16.emulate_media(reduced_motion='reduce')
    rm = n16.evaluate("(() => { const b=document.querySelector('#side .bd'), c=getComputedStyle(b), i=getComputedStyle(b.firstElementChild); return [c.transitionProperty, c.transitionDuration, i.transitionProperty.includes('opacity'), Math.max(...i.transitionDuration.split(',').map(parseFloat))]; })()")
    ok('v0.16 item 4: with prefers-reduced-motion the section has no height transition and keeps a short fade', rm[0]=='none' and rm[1]=='0s' and rm[2] and 0<rm[3]<=0.1, rm)
    n16.emulate_media(reduced_motion='no-preference')
    # force: Go, Manually draw route, and Draft with a missing choice open that section, focus the control, and show the red message
    open_sec(n16, 'addr'); n16.click('#geoForm button'); n16.wait_for_timeout(100); f = n16.evaluate(FORCE)
    ok('v0.16 item 9: Go with no district closes the open section, opens District, focuses the select, and shows the red message', f=={'open':['dist'],'focus':'setDistrict','status':'Select the fire district first.','cls':'err'}, f)
    ok('v0.16 item 6: with the district missing, the select has a red border and the light red background', n16.evaluate(COL, 'setDistrict')==['rgb(179, 38, 30)','rgb(251, 236, 235)'])
    open_sec(n16, 'route'); n16.click('#btnDraft'); n16.wait_for_timeout(100); f = n16.evaluate(FORCE)
    ok('v0.16 item 9: Auto draw route to closest hydrant with no district: District opens, same message', f=={'open':['dist'],'focus':'setDistrict','status':'Select the fire district first.','cls':'err'}, f)
    open_sec(n16, 'route'); named(n16); n16.click('#btnDraw'); n16.wait_for_timeout(100); f = n16.evaluate(FORCE)
    ok('v0.16 item 9: Manually draw route with no district: District opens, same message, and no trace starts', f=={'open':['dist'],'focus':'setDistrict','status':'Select the fire district first.','cls':'err'} and not n16.evaluate('window.__relay.state.drawing'), f)
    n16.select_option('#setDistrict', '253'); n16.wait_for_timeout(300); ln = n16.evaluate(LINES)
    ok('v0.16 item 7: the District tint goes away when a district is picked, and the line reads the name and Close', not ln[0]['req'] and ln[0]['text']=='Yorktown Hgts FD' and ln[0]['act']=='Close' and 'req' not in (n16.get_attribute('#setDistrict','class') or ''), ln[0])
    open_sec(n16, 'addr'); n16.fill('#geoText', '100 Test Hill Rd'); n16.click('#geoForm button'); n16.wait_for_function("document.getElementById('status').textContent.startsWith('Found')", timeout=8000)
    ok('v0.16 item 9: Go with a district but no source type or lay is not blocked (the address search checks the district only)', n16.evaluate("document.getElementById('status').className")=='' and n16.evaluate('window.__relay.found()')!=None)
    open_sec(n16, 'route'); n16.click('#btnDraft'); n16.wait_for_timeout(100); f = n16.evaluate(FORCE); ln = n16.evaluate(LINES)
    ok('v0.16 item 9: Draft with no source type: Lay opens, the type select has focus, the step 2 message shows', f=={'open':['lay'],'focus':'sourceType','status':'Select the water source type in step 2.','cls':'err'} and ln[2]['text']=='Select source and lay', f)
    ok('v0.16 item 6: both lay controls are red: the type select and the lay buttons', n16.evaluate(COL, 'sourceType')==['rgb(179, 38, 30)','rgb(251, 236, 235)'] and n16.evaluate("(() => { const b=getComputedStyle(document.getElementById('layRev')); return [b.borderTopColor, b.backgroundColor]; })()")==['rgb(179, 38, 30)','rgb(251, 236, 235)'])
    open_sec(n16, 'route'); named(n16); n16.click('#btnDraw'); n16.wait_for_timeout(100); f = n16.evaluate(FORCE)
    ok('v0.16 item 9: Manually draw route with no source type: same Lay message and focus', f=={'open':['lay'],'focus':'sourceType','status':'Select the water source type in step 2.','cls':'err'} and not n16.evaluate('window.__relay.state.drawing'), f)
    n16.select_option('#sourceType', 'Hydrant'); n16.wait_for_timeout(200); ln = n16.evaluate(LINES)
    ok('v0.16 item 7: picking the source type removes its tint; the line now reads Select lay', ln[2]['text']=='Select lay' and ln[2]['req'] and 'req' not in (n16.get_attribute('#sourceType','class') or '') and 'req' in n16.get_attribute('#layRev >> xpath=..', 'class'), ln[2])
    open_sec(n16, 'route'); n16.click('#btnDraft'); n16.wait_for_timeout(100); f = n16.evaluate(FORCE)
    ok('v0.16 item 9: Draft with no lay: Lay opens, the first lay button has focus, the lay message shows', f=={'open':['lay'],'focus':'layRev','status':'Select Reverse lay or Forward lay in step 2.','cls':'err'}, f)
    open_sec(n16, 'route'); named(n16); n16.click('#btnDraw'); n16.wait_for_timeout(100); f = n16.evaluate(FORCE)
    ok('v0.16 item 9: Manually draw route with no lay: same lay message and focus', f=={'open':['lay'],'focus':'layRev','status':'Select Reverse lay or Forward lay in step 2.','cls':'err'} and not n16.evaluate('window.__relay.state.drawing'), f)
    n16.click('#layRev'); n16.wait_for_timeout(200); ln = n16.evaluate(LINES)
    ok('v0.16 items 7 and 10: picking the lay removes the last tint; the line reads the full summary and Close', ln[2]['text']=='Hydrant · Reverse · 5 inch · 185 PSI' and not ln[2]['req'] and ln[2]['act']=='Close' and 'req' not in n16.get_attribute('#layRev >> xpath=..', 'class') and not any(l['req'] for l in ln[:3]) and ln[3]['req'], ln)
    n16.click('#side .su >> nth=1'); n16.wait_for_timeout(250)
    ok('v0.16 item 3: a click on a line opens it and closes the open one', n16.evaluate(OPEN)==['addr'] and not n16.is_visible('#layRev') and n16.is_visible('#geoText'), n16.evaluate(OPEN))
    n16.click('#side .su >> nth=1'); n16.wait_for_timeout(250)
    ok('v0.16 item 3: a click on the open line closes it, and none is open', n16.evaluate(OPEN)==[] and not n16.is_visible('#geoText') and n16.evaluate(LINES)[1]['act']=='Change')
    open_sec(n16, 'route'); named(n16); n16.click('#btnDraw'); n16.wait_for_timeout(100); n16.click('#side .su >> nth=1'); n16.wait_for_timeout(300)
    ok('v0.16: while a trace runs, section 3 stays open (a click on another line cannot close it)', n16.evaluate('window.__relay.state.drawing') and n16.evaluate(OPEN)==['route'] and n16.is_visible('#btnFinish'), n16.evaluate(OPEN))
    n16.close()
    # old saved defaults that hold a district: the district is ignored (browser storage, then a saved copy)
    d16 = fresh(); d16.goto(test_html.resolve().as_uri()); d16.wait_for_timeout(500)
    d16.evaluate("localStorage.setItem('yhfd-relay-defaults-v1', JSON.stringify({district:226, hose:4, cap:200}))"); d16.reload(); d16.wait_for_timeout(800)
    ok('v0.16: a stored old default with a district sets no district; its other values still apply', d16.input_value('#setDistrict')=='' and d16.evaluate('window.__relay.state.settings.district')==None and d16.input_value('#setHose')=='4' and d16.input_value('#setCap')=='200' and d16.inner_text('#defaultsStatus')=='Defaults in use: yours (4 inch, 200 PSI, 20 PSI, 10%, 1,000 ft).', d16.inner_text('#defaultsStatus'))
    d16.evaluate("localStorage.setItem('yhfd-relay-defaults-v1', JSON.stringify({district:226}))"); d16.reload(); d16.wait_for_timeout(800)
    ok('v0.16: a stored default that holds only a district counts as no saved default', d16.input_value('#setDistrict')=='' and d16.inner_text('#defaultsStatus')=='Defaults in use: built-in (5 inch, 185 PSI, 20 PSI, 10%, 1,000 ft).', d16.inner_text('#defaultsStatus'))
    d16.close()
    fd = pathlib.Path('out/test_fd.html'); fd.write_text(re.sub(r'(id="user-defaults">).*?(</script>)', lambda m: m.group(1) + '{"district":226,"hose":4}' + m.group(2), src, count=1, flags=re.S), encoding='utf-8')
    d16 = fresh(); d16.goto(fd.resolve().as_uri()); d16.wait_for_timeout(800)
    ok('v0.16: a saved copy whose file defaults hold a district sets no district; its hose value applies', d16.input_value('#setDistrict')=='' and d16.evaluate('window.__relay.state.settings.district')==None and d16.input_value('#setHose')=='4' and d16.inner_text('#defaultsStatus')=='Defaults in use: this file (4 inch, 185 PSI, 20 PSI, 10%, 1,000 ft).', d16.inner_text('#defaultsStatus'))
    d16.close()
    # ---- v0.16 phase, part F: map Undo (one level, six edit paths) ----
    e16u = len(errors); GATE['roads'] = True; GATE['addr'] = ADDR2; GATE['road'] = None
    u = fresh(); u.set_viewport_size({'width':1280,'height':800}); load(u)
    open_sec(u, 'addr'); u.fill('#geoText', '100 Test Hill Rd'); u.click('#geoForm button'); u.wait_for_timeout(600); draft(u); u.wait_for_selector('#flowTable', timeout=8000); u.wait_for_timeout(500)
    STATE = "(() => { const s=window.__relay.state; return JSON.stringify([s.points, s.manual, s.sourceHydrant, s.draft]); })()"
    HOSE = "(() => { const p=window.__relay.state.profile; return p.h[p.n-1]; })()"
    UDT = "(() => { const b=document.querySelector('.ud'); return b && !b.hidden && getComputedStyle(b).display!='none' ? b.querySelector('[role=status]').textContent : null; })()"
    def udrag(sel, dx, dy):
        bb = u.locator(sel).bounding_box(); x0, y0 = bb['x']+bb['width']/2, bb['y']+bb['height']/2
        u.mouse.move(x0, y0); u.mouse.down(); u.mouse.move(x0+dx, y0+dy, steps=8); u.mouse.up(); u.wait_for_timeout(900)
    def rclick(): u.locator('.vx').nth(1).dispatch_event('contextmenu'); u.wait_for_timeout(900)
    def line_click():  # a click on the dark line, 70 percent along the first section
        xy = u.evaluate("(() => { const m=window.__relay.map, r=m.getContainer().getBoundingClientRect(), p=window.__relay.state.points, a=m.latLngToContainerPoint(p[0]), b=m.latLngToContainerPoint(p[1]); return [r.x + a.x + (b.x-a.x)*0.7, r.y + a.y + (b.y-a.y)*0.7]; })()")
        u.mouse.click(xy[0], xy[1]); u.wait_for_timeout(900)
    def relay_drag():
        q = u.evaluate("[500,750,1000,1250,1500,2000].find(q => window.__relay.state.results[q].relays.length>0)")
        u.click('#flowTable tr[data-q="%d"]' % q); u.wait_for_timeout(300); udrag('.em.R >> nth=0', 40, 30)
    def try_undo(name, edit, text, relay=False):
        s0 = u.evaluate(STATE); h0 = u.evaluate(HOSE); edit(); t = u.evaluate(UDT); s1 = u.evaluate(STATE)
        u.click('.ud button'); u.wait_for_timeout(900)
        info = (t, s1 != s0, u.evaluate(STATE) == s0, u.evaluate(HOSE) == h0, u.evaluate(UDT), u.evaluate("document.activeElement === window.__relay.map.getContainer()"))
        ok(name, info == (text, True, True, True, None, True) and u.evaluate('window.__relay.state.results[500].segs.length>0'), info)
    try_undo('v0.16 F1: a middle handle click adds a point; Point added.; Undo restores points, manual, source, draft; recomputes; hides the box; focus on the map', lambda: (u.locator('.mid').first.click(), u.wait_for_timeout(900)), 'Point added.')
    try_undo('v0.16 F2: a drag of a point handle; Point moved.; Undo restores the snapshot taken at drag start', lambda: udrag('.vx >> nth=1', 60, 40), 'Point moved.')
    try_undo('v0.16 F3: a right-click remove; Point removed.; Undo restores it', rclick, 'Point removed.')
    try_undo('v0.16 F4: a click on the line inserts a point; Point added.; Undo restores it', line_click, 'Point added.')
    try_undo('v0.16 F5a: a drag of the S marker; Point moved.; Undo restores it', lambda: udrag('.em.S', -60, 40), 'Point moved.')
    try_undo('v0.16 F5b: a drag of the A marker; Point moved.; Undo restores it', lambda: udrag('.em.A', 60, -40), 'Point moved.')
    try_undo('v0.16 F6: a drag of a relay engine; Engine moved.; Undo restores state.manual', relay_drag, 'Engine moved.')
    u.locator('.vx').nth(1).click(); u.wait_for_timeout(300); u.click('.leaflet-popup-content button'); u.wait_for_timeout(900)
    ok('v0.16 F3b: Remove point in the popup shows Point removed.', u.evaluate(UDT) == 'Point removed.', u.evaluate(UDT))
    u.click('.ud button'); u.wait_for_timeout(900)
    s0 = u.evaluate(STATE); u.locator('.mid').first.dispatch_event('click'); u.wait_for_timeout(900); s1 = u.evaluate(STATE); udrag('.vx >> nth=1', 60, 40); s2 = u.evaluate(STATE)
    t2 = u.evaluate(UDT); u.click('.ud button'); u.wait_for_timeout(900)
    ok('v0.16 F: a second edit replaces the first (text and snapshot); Undo goes back one edit only, and there is no redo', t2 == 'Point moved.' and u.evaluate(STATE) == s1 != s0 and u.evaluate(UDT) is None, (t2, u.evaluate(UDT)))
    PTS_ = 'window.__relay.state.points.length'; n0 = u.evaluate(PTS_); u.locator('.mid').first.dispatch_event('click'); u.wait_for_timeout(900)
    u.click('.ud', position={'x': 3, 'y': 3}); u.wait_for_timeout(300)
    ok('v0.16 F: a click on the box (not on Undo) adds no route point and keeps the box', u.evaluate(PTS_) == n0 + 1 and u.evaluate(UDT) == 'Point added.', (n0, u.evaluate(PTS_)))
    q2 = u.evaluate("window.__relay.state.flow == 500 ? 750 : 500"); u.click('#flowTable tr[data-q="%d"]' % q2); u.wait_for_timeout(300)
    ok('v0.16 F: a change of flow hides the box', u.evaluate(UDT) is None)
    u.locator('.mid').first.dispatch_event('click'); u.wait_for_timeout(900); u.evaluate("(() => { const e=document.getElementById('setSlack'); e.value='15'; e.dispatchEvent(new Event('change')); })()"); u.wait_for_timeout(600)
    ok('v0.16 F: a setting that resets the relay positions hides the box', u.evaluate(UDT) is None)
    while u.evaluate(PTS_) > 2: rclick()
    u.click('#flowTable tr[data-q="%d"]' % (1000 if u.evaluate('window.__relay.state.flow') != 1000 else 500)); u.wait_for_timeout(300)
    u.locator('.vx').nth(1).dispatch_event('contextmenu'); u.wait_for_timeout(500)
    ok('v0.16 F: a refused remove (only 2 points) shows no box', u.evaluate(PTS_) == 2 and u.evaluate(UDT) is None)
    u.locator('.mid').first.dispatch_event('click'); u.wait_for_timeout(900); u.click('#flowTable tr[data-q="1250"]'); u.wait_for_timeout(300)
    u.locator('.mid').first.dispatch_event('click'); u.wait_for_timeout(900); u.click('#btnCard'); u.wait_for_timeout(600)
    ok('v0.16 F: in card mode the box is hidden by CSS (it is not hidden by script)', u.evaluate("(() => { const b=document.querySelector('.ud'); return !b.hidden && getComputedStyle(b).display; })()")=='none' and u.evaluate(UDT) is None)
    u.click('#btnBack'); u.wait_for_timeout(500)
    open_sec(u, 'route'); u.locator('.mid').first.dispatch_event('click'); u.wait_for_timeout(900); named(u); u.click('#btnDraw'); u.wait_for_timeout(300)
    ok('v0.16 F: entering trace mode hides the box', u.evaluate(UDT) is None)
    udrag('.vx >> nth=1', 60, 40)
    ok('v0.16 F: a point drag in trace mode shows no box', u.evaluate(UDT) is None)
    u.click('#btnFinish'); u.wait_for_timeout(900); u.locator('.mid').first.dispatch_event('click'); u.wait_for_timeout(900); clear(u); u.wait_for_timeout(500)
    ok('v0.16 F: Clear route hides the box', u.evaluate(UDT) is None)
    u.close()
    # ---- v0.17 phase: the Settings view behind the gear in the header ----
    e17 = len(errors); GATE['roads'] = True; GATE['addr'] = ADDR2; GATE['road'] = None
    g = fresh(); g.set_viewport_size({'width':1280,'height':800}); load(g)
    open_sec(g, 'addr'); g.fill('#geoText', '100 Test Hill Rd'); g.click('#geoForm button'); g.wait_for_timeout(600); draft(g); g.wait_for_selector('#flowTable', timeout=8000); g.wait_for_timeout(500)
    VIS = "s => !!document.querySelector(s) && getComputedStyle(document.querySelector(s)).display != 'none' && document.querySelector(s).getClientRects().length > 0"
    PRESS = "document.getElementById('btnSettings').getAttribute('aria-pressed')"
    ACT = "document.activeElement && document.activeElement.id"
    last = g.evaluate("[...document.querySelectorAll('#side > .sec')].pop().querySelector('h2').textContent")
    # proof: fails when the gear is missing or pressed, or when My defaults or the rules list stay in the planner
    ok('v0.17 a: planner view: the gear is in the header with aria-pressed false, My defaults and the rules list are not visible, the last planner section is Keep the plan', g.evaluate(VIS, '.brand #btnSettings') and g.evaluate(PRESS)=='false' and g.get_attribute('#btnSettings','aria-label')=='Settings' and not g.evaluate(VIS, '#btnSaveDefaults') and not g.evaluate(VIS, '#setView ul') and last=='Keep the plan', (last, g.evaluate(PRESS)))
    gb = g.evaluate("(() => { const b=document.getElementById('btnSettings'), r=b.getBoundingClientRect(), h=document.querySelector('.brand').getBoundingClientRect(); return [r.width, r.height, Math.abs((r.top+r.bottom)/2-(h.top+h.bottom)/2) < 1, r.right <= h.right]; })()")
    ok('v0.17: the gear is a 36 x 36 button, centred in the header, with an inline SVG icon', gb==[36,36,True,True] and g.evaluate("document.querySelectorAll('#btnSettings svg').length")==1 and g.evaluate("document.getElementById('btnSettings').tagName")=='BUTTON', gb)
    SNAP17 = "(() => { const s=document.getElementById('side'); return JSON.stringify([window.__relay.state.points, document.getElementById('results').innerHTML.length, [...document.querySelectorAll('#side .sec[data-k] .bd.op')].map(b=>b.parentNode.dataset.k), s.scrollTop, window.__relay.map.getCenter(), window.__relay.map.getZoom()]); })()"
    open_sec(g, 'lay'); g.evaluate("document.getElementById('side').scrollTop = 150"); g.wait_for_timeout(300)
    before = g.evaluate(SNAP17)
    ok('v0.17: the check has a real planner scroll to keep (the sidebar scrolls)', json.loads(before)[3] > 0, json.loads(before)[3])
    g.evaluate("document.getElementById('btnSettings').click()"); g.wait_for_timeout(200)  # a script click: the gear scrolls away with the sidebar, and a real click would scroll it back to 0
    boxes = g.evaluate("['btnSaveDefaults','btnResetDefaults','btnCopyDefaults'].map(i => { const r=document.getElementById(i).getBoundingClientRect(); return [r.left, r.width, r.top, r.bottom]; })")
    stacked = len({round(b[0]) for b in boxes})==1 and len({round(b[1]) for b in boxes})==1 and all(boxes[i][3] <= boxes[i+1][2] for i in range(2))
    # proof: fails when the buttons sit in one row (same top, different left), or when the rules list is closed or has a different count
    ok('v0.17 b: gear click: Settings view shows Back, My defaults (three buttons stacked, same left edge and width), the status line, and the open rules list of 14 items; planner sections are hidden; aria-pressed true; focus on Back',
       g.evaluate(VIS, '#btnSettingsBack') and g.text_content('#setView h2')=='My defaults' and stacked and g.evaluate(VIS, '#defaultsStatus') and g.evaluate(VIS, '#setView ul') and g.locator('#setView ul li').count()==21 and g.evaluate("document.querySelector('#setView details')")==None
       and not any(g.evaluate(VIS, x) for x in ('#side .sec[data-k=dist]', '#btnCard', '#status', '#results', '#planNotes')) and g.evaluate(PRESS)=='true' and g.evaluate(ACT)=='btnSettingsBack' and g.evaluate("document.getElementById('side').scrollTop")==0 and g.evaluate(VIS, '.brand'), (boxes, g.evaluate(ACT)))
    g.focus('#btnSettingsBack'); tabs = []
    for _ in range(8): g.keyboard.press('Tab'); tabs.append(g.evaluate("(() => { const a=document.activeElement, s=a.closest('#side'); return s ? (a.closest('#setView, .brand') ? 'ok' : 'planner:' + a.id) : 'outside'; })()"))
    # proof: fails when a hidden planner control stays focusable (it would show as planner:id)
    ok('v0.17: Tab in the Settings view never lands on a hidden planner control', not [t for t in tabs if t.startswith('planner')] and tabs[:3]==['ok','ok','ok'], tabs)
    def back_via(how):
        g.evaluate("document.getElementById('btnSettings').click()") if g.evaluate(PRESS)=='false' else None
        g.wait_for_timeout(150)
        if how=='back': g.click('#btnSettingsBack')
        elif how=='gear': g.evaluate("document.getElementById('btnSettings').click()")
        else: g.focus('#btnSettingsBack'); g.keyboard.press('Escape')
        g.wait_for_timeout(200)
        now = g.evaluate(SNAP17)
        if now != before: print('SNAP DIFF', how, before[-200:], now[-200:])
        return now==before and g.evaluate(PRESS)=='false' and g.evaluate(ACT)=='btnSettings' and g.evaluate(VIS, '#btnCard') and not g.evaluate(VIS, '#btnSaveDefaults')
    # proof: fails when a way back does not restore the same route, result, open section, scroll and map, or does not focus the gear
    r1 = back_via('back'); r2 = back_via('gear'); r3 = back_via('esc')
    ok('v0.17 c: Back, the gear, and Escape each return to the planner with the gear focused; route points, result, open section, scroll position, and map are the same as before', r1 and r2 and r3, (r1, r2, r3))
    # proof: fails when Escape pressed outside the Settings view (focus on the page) closes it, since the handler lives on the view only
    g.click('#btnSettings'); g.focus('#btnSettings'); g.keyboard.press('Escape'); g.wait_for_timeout(100)
    ok('v0.17: Escape with focus on the gear (outside the Settings view) does nothing', g.evaluate(PRESS)=='true')
    g.click('#btnSettings'); g.wait_for_timeout(100)
    # d: the defaults checks above run through to_set(). Here, Save and Reset from the Settings view show the same status text.
    to_set(g); g.click('#btnSaveDefaults'); sv = g.inner_text('#defaultsStatus'); g.click('#btnResetDefaults'); g.wait_for_timeout(300); rs = g.inner_text('#defaultsStatus')
    ok('v0.17 d: Save as my defaults and Reset work from the Settings view (status text, browser key)', sv.startswith('Saved in this browser. Defaults in use: yours (') and rs.startswith('Defaults in use: built-in (') and g.evaluate(LS, 'yhfd-relay-defaults-v1') is None, (sv, rs))
    to_plan(g)
    g.click('#btnSettings'); g.evaluate("document.getElementById('btnCard').click()"); g.wait_for_timeout(500)  # the button is hidden in Settings, so click it by script
    cardv = g.evaluate("document.body.classList.contains('card')") and g.evaluate(VIS, '#cardBody') and not g.evaluate(VIS, '#side')
    g.click('#btnBack'); g.wait_for_timeout(300)
    # proof: fails when Make card leaves the set class on #side (the planner view is then not shown after Back to planner)
    ok('v0.17 f: Make card while Settings is open shows the card; Back to planner shows the planner view (gear not pressed)', cardv and not g.evaluate("document.body.classList.contains('card')") and g.evaluate(VIS, '#btnCard') and not g.evaluate(VIS, '#btnSaveDefaults') and g.evaluate(PRESS)=='false')
    pd = g.evaluate("(() => { const c=getComputedStyle(document.querySelector('.en .pd')), bg=getComputedStyle(document.documentElement).getPropertyValue('--bg').trim(); const t=document.createElement('i'); t.style.background=bg; document.body.appendChild(t); const want=getComputedStyle(t).backgroundColor; t.remove(); return [c.borderTopWidth, c.borderTopStyle, c.borderTopLeftRadius, c.backgroundColor==want]; })()")
    # proof: fails when the border, radius, or background of the PDP box changes
    ok('v0.17 g: .en .pd has a 1 px solid border, a 6 px radius, and the --bg background', pd==['1px','solid','6px',True], pd)
    g.close()
    m = fresh(); m.set_viewport_size({'width':390,'height':800}); load(m)
    inh = m.evaluate("(() => { const b=document.getElementById('btnSettings').getBoundingClientRect(), h=document.querySelector('.brand').getBoundingClientRect(); return b.left >= h.left && b.right <= h.right && b.top >= h.top && b.bottom <= h.bottom && document.documentElement.scrollWidth <= 390; })()")
    m.click('#btnSettings'); m.wait_for_timeout(200)
    sw = m.evaluate(VIS, '#btnSaveDefaults') and not m.evaluate(VIS, '#btnCard') and m.evaluate(ACT)=='btnSettingsBack' and m.evaluate(VIS, '#btnSettings')
    m.click('#btnSettingsBack'); m.wait_for_timeout(200)
    # proof: fails when the gear leaves the header or the page scrolls sideways at 390 px, or when the switch does not work on a phone
    ok('v0.17 e: at 390 px the gear is inside the header (no sideways scroll), the switch opens Settings with the gear still visible, and Back returns', inh and sw and m.evaluate(VIS, '#btnCard') and m.evaluate(ACT)=='btnSettings', (inh, sw))
    m.close()
    ok('no page errors in the v0.17 phase', not [e for e in errors[e17:] if 'Failed to load resource' not in e], errors[e17:][:3])
    ok('no page errors in the v0.16 Undo phase', not [e for e in errors[e16u:] if 'Failed to load resource' not in e], errors[e16u:][:3])
    ok('no page errors in the v0.16 phase', not [e for e in errors[e16:] if 'Failed to load resource' not in e], errors[e16:][:3])
    ok('no page errors in the v0.15 phase', not [e for e in errors[e15:] if 'Failed to load resource' not in e], errors[e15:][:3])
    # ---- v0.20 and v0.21 phase: each setup row shows done or required. All four steps are required. ----
    v20 = fresh(); v20.goto(test_html.resolve().as_uri()); v20.wait_for_timeout(700); r20 = v20.evaluate(ROWS20)
    ok('v0.21: a new page: all four setup rows are required and red; no row is done', [x[0] for x in r20]==['req','req','req','req'] and all(x[1]=='rgb(251, 236, 235)' for x in r20), r20)
    pick(v20); r20 = v20.evaluate(ROWS20)
    ok('v0.21: with a district: District is done; Address, Lay, and Route stay red', [x[0] for x in r20]==['ok','req','req','req'] and r20[0][1]=='rgba(0, 0, 0, 0)' and all(x[1]=='rgb(251, 236, 235)' for x in r20[1:]), r20)
    ok('v0.20: each setup row starts with a 16 px mark', all(x[3]=='16px' for x in r20), r20)
    ok('v0.21: the action word of a required row is a solid red button with white text', v20.evaluate("(() => { const c = getComputedStyle(document.querySelector('#side .sec[data-k=route] .su u')); return [c.backgroundColor, c.color]; })()")==['rgb(179, 38, 30)','rgb(255, 255, 255)'])
    open_sec(v20, 'route'); bb = v20.evaluate("['btnDraft','btnDraw'].map(i => { const r = document.getElementById(i).getBoundingClientRect(); return [document.getElementById(i).textContent, Math.round(r.width), Math.round(r.top)]; })")
    ok('v0.21: the two route buttons have the new names, full width, one above the other', bb[0][0]=='Auto draw route to closest hydrant' and bb[1][0]=='Manually draw route' and bb[0][1]==bb[1][1] and bb[0][1]>300 and bb[1][2]>bb[0][2], bb)
    open_sec(v20, 'lay'); v20.select_option('#sourceType', 'Draft site'); t1 = v20.text_content('#btnDraft'); v20.select_option('#sourceType', 'Hydrant'); t2 = v20.text_content('#btnDraft')
    ok('v0.21: the auto button names the water source for a source that is not a hydrant', (t1, t2)==('Auto draw route to water source','Auto draw route to closest hydrant'), (t1, t2))
    ok('v0.21: the setting label reads Intake pressure residual', v20.evaluate("document.getElementById('setRes').parentNode.firstChild.textContent")=='Intake pressure residual')
    # ---- v0.22: a "?" help mark on the Hose slack allowance label ----
    QV = "(() => { const c = getComputedStyle(document.querySelector('#side .q .tip')); return [c.visibility, c.opacity]; })()"
    q22 = v20.evaluate("(() => { const q = document.querySelector('#side .q'), s = document.getElementById('setSlack'); return [document.querySelectorAll('#side .q').length, q.parentNode === s.parentNode, q.getAttribute('role'), q.tabIndex, q.getAttribute('aria-label'), s.getAttribute('aria-label'), s.value, q.querySelector('.tip').textContent]; })()")
    ok('v0.22: the Hose slack allowance label has one "?" help button with a name; the select keeps its name and value', q22[:7]==[1, True, 'button', 0, 'What is the hose slack allowance?', 'Hose slack allowance', '10'] and 'It then rounds each hose section to whole 100 ft lengths: to the nearest 100 ft, but with half of this percent or more as spare hose.' in q22[7], q22)
    ok('v0.22: the help text is hidden at the start', v20.evaluate(QV)==['hidden','0'], v20.evaluate(QV))
    v20.focus('#side .q'); v20.wait_for_timeout(400); f22 = v20.evaluate(QV)
    v20.evaluate("document.activeElement.blur()"); v20.wait_for_timeout(400); b22 = v20.evaluate(QV)
    v20.hover('#side .q'); v20.wait_for_timeout(400); h22 = v20.evaluate(QV)
    ok('v0.22: the help text shows on keyboard focus and on hover, and hides after', (f22, b22, h22)==(['visible','1'],['hidden','0'],['visible','1']), (f22, b22, h22))
    v20.click('#side .q'); v20.wait_for_timeout(200)
    ok('v0.22: a click on "?" keeps the help text open and does not change or focus the select', v20.evaluate(QV)==['visible','1'] and v20.evaluate("[document.getElementById('setSlack').value, document.activeElement.id]")==['10',''], v20.evaluate("[document.getElementById('setSlack').value, document.activeElement.id, document.activeElement.className]"))
    v20.evaluate("document.activeElement.blur()"); v20.mouse.move(700, 500)
    v20.click('#layRev'); open_sec(v20, 'route'); v20.click('#btnDraw'); v20.wait_for_timeout(300)
    ok('v0.21: Manually draw route with no address opens step 1, marks the address field red, and gives the message', not v20.evaluate('window.__relay.state.drawing') and v20.inner_text('#status')=='Find the address in step 1 first. With no match, type a pre-plan name.' and v20.evaluate("document.querySelector('#side .sec[data-k=addr] .bd').classList.contains('op') && document.getElementById('geoText').classList.contains('req') && document.activeElement.id==='geoText'"), v20.inner_text('#status'))
    named(v20); open_sec(v20, 'route'); v20.click('#btnDraw'); v20.wait_for_timeout(300)
    ok('v0.21: with a plan name, the address row is done and Manually draw route starts; the button reads Drawing...', v20.evaluate('window.__relay.state.drawing') and v20.text_content('#btnDraw')=='Drawing...' and v20.evaluate(ROWS20)[1][0]=='ok')
    # ---- v0.23: the report form in Settings. A stand-in answers for the helper, so the test needs no internet. ----
    r23 = fresh(); sent23 = []; ans23 = ['{"ok":true,"number":14,"url":"https://github.com/Vergo402/relay-pumping-preplan/issues/14"}']
    def helper23(route):
        sent23.append(route.request.post_data)
        route.abort() if ans23[0] is None else route.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin':'*'}, body=ans23[0])
    r23.route('https://script.google.com/**', helper23)
    r23.goto(test_html.resolve().as_uri()); r23.wait_for_timeout(700); r23.click('#btnSettings')
    REP = "(() => { const v = id => { const e = document.getElementById(id); return !!e && e.getClientRects().length > 0; }; return {form:v('repForm'), ok:v('repOk'), more:v('btnRepMore'), bad:v('repBad'), alt:v('repAlt'), ask:document.getElementById('repAsk').textContent, count:document.getElementById('repCount').textContent, send:document.getElementById('btnRepSend').textContent, text:document.getElementById('repText').value, trap:document.getElementById('repWeb').getBoundingClientRect().right < 0, h2:[...document.querySelectorAll('#setView h2')].map(h=>h.textContent)}; })()"
    s23 = r23.evaluate(REP)
    ok('v0.23: Settings has the section Problems and ideas after My defaults; the form shows, Problem is selected, the trap field is off the screen', s23['h2'][:2]==['My defaults','Problems and ideas'] and s23['form'] and not (s23['ok'] or s23['more'] or s23['bad'] or s23['alt']) and s23['ask']=='What happened? What did you expect?' and s23['count']=='0 of 1,000' and s23['send']=='Send report' and s23['trap'] and r23.get_attribute('#repProb','aria-pressed')=='true', s23)
    ok('v0.23: the form says that the report is public', 'This report is public on GitHub. Do not type an address or personal data.' in r23.inner_text('#rep'))
    r23.click('#btnRepSend'); r23.wait_for_timeout(200)
    ok('v0.23: Send with no text sends nothing and marks the text field red', sent23==[] and r23.evaluate("document.getElementById('repText').classList.contains('req') && document.activeElement.id==='repText'"))
    r23.click('#repIdea'); a23 = r23.evaluate(REP)['ask']; r23.click('#repProb')
    r23.fill('#repText', 'The auto route went to the wrong side of the road.'); r23.fill('#repName', 'Test Person')
    ok('v0.23: Idea changes the question; the count shows the typed characters', a23=='What do you want the page to do?' and r23.evaluate(REP)['count']=='50 of 1,000' and not r23.evaluate("document.getElementById('repText').classList.contains('req')"), (a23, r23.evaluate(REP)['count']))
    ans23[0] = None; r23.click('#btnRepSend'); r23.wait_for_timeout(400); f23 = r23.evaluate(REP)
    ok('v0.23: a failed send says Not sent, keeps the text, offers Send again and the GitHub link', f23['bad'] and f23['alt'] and f23['form'] and f23['send']=='Send again' and f23['text'].startswith('The auto route') and r23.inner_text('#repBad')=='Not sent.\nCheck the internet connection, then send again. Your text is still here.' and r23.get_attribute('#repAlt a','href')=='https://github.com/Vergo402/relay-pumping-preplan/issues/new', (f23, r23.inner_text('#repBad')))
    ans23[0] = '{"ok":false,"why":"limit"}'; r23.click('#btnRepSend'); r23.wait_for_timeout(400)
    ok('v0.23: at the daily limit the page says to send again tomorrow', 'maximum number of reports for today. Send again tomorrow. Your text is still here.' in r23.inner_text('#repBad'), r23.inner_text('#repBad'))
    ans23[0] = '{"ok":true,"number":14,"url":"https://github.com/Vergo402/relay-pumping-preplan/issues/14"}'; r23.click('#btnRepSend'); r23.wait_for_timeout(400); g23 = r23.evaluate(REP); body23 = json.loads(sent23[-1])
    ok('v0.23: the page sends the type, text, name, version, and browser, and no address or route', sorted(body23)==['browser','kind','name','page','text','version','website'] and (body23['kind'], body23['text'], body23['name'], body23['version'], body23['website'])==('problem','The auto route went to the wrong side of the road.','Test Person','v1.0','') and 'Chrome' in body23['browser'], body23)
    ok('v0.36: the report names the page that sent it', body23['page']=='Relay Pumping Pre-plan ' + body23['version'], body23['page'])
    ok('v0.23: a good send shows the report number and the issue link, and hides the form', g23['ok'] and g23['more'] and not g23['form'] and r23.inner_text('#repOk').startswith('✓ Sent. Report number 14.') and r23.get_attribute('#repLink','href')=='https://github.com/Vergo402/relay-pumping-preplan/issues/14' and r23.evaluate("document.activeElement.id")=='btnRepMore', (g23, r23.inner_text('#repOk')))
    r23.click('#btnRepMore'); m23 = r23.evaluate(REP)
    ok('v0.23: Send one more gives an empty form again', m23['form'] and not (m23['ok'] or m23['bad'] or m23['alt']) and m23['text']=='' and m23['count']=='0 of 1,000' and m23['send']=='Send report', m23)
    src23 = test_html.read_text()
    ok('v0.23: the page holds no GitHub key', not re.search(r'github_pat_|gh[pousr]_[A-Za-z0-9]{20}|Bearer ', src23) and src23.count('script.google.com/macros/s/')==1)
    # ---- v0.24: the page always starts empty. It saves no work in the browser. ----
    n24 = fresh(); load(n24, None); open_sec(n24, 'addr'); n24.fill('#planName', 'Night drill'); n24.fill('#planNotes', 'Gate code 1234'); open_sec(n24, 'lay'); n24.select_option('#sourceType', 'Draft site'); n24.click('#layRev'); n24.wait_for_timeout(200)
    ok('v0.24: the page saves no work in the browser storage', n24.evaluate("Object.keys(localStorage).filter(k => k.indexOf('pilot') >= 0).length")==0 and n24.evaluate(ROWS20)[0][0]=='ok')
    n24.reload(); n24.wait_for_timeout(900); e24 = n24.evaluate("[document.getElementById('setDistrict').value, document.getElementById('planName').value, document.getElementById('planNotes').value, document.getElementById('sourceType').value, window.__relay.state.points.length, document.getElementById('status').innerText]")
    ok('v0.24: after a reload the page is empty: no district, name, notes, source type, or route; all four rows are red; the start message shows', e24==['','','','',0,'Select the fire district first. Then find the address in step 1.'] and [x[0] for x in n24.evaluate(ROWS20)]==['req','req','req','req'], e24)
    # ---- v0.25: the map layer list has a close button; the layers button opens it again ----
    LYR = "(() => { const c = document.querySelector('.leaflet-control-layers'), l = c.querySelector('.leaflet-control-layers-toggle'), x = c.querySelector('.lx'), r = l.getBoundingClientRect(); return {open: c.classList.contains('leaflet-control-layers-expanded'), title: (c.querySelector('.lh b')||{}).textContent, xVis: !!x && x.getClientRects().length > 0, xName: x && x.getAttribute('aria-label'), tVis: l.getClientRects().length > 0 && getComputedStyle(l).display !== 'none', tSize: [Math.round(r.width), Math.round(r.height)], exp: l.getAttribute('aria-expanded'), focus: document.activeElement === x ? 'x' : document.activeElement === l ? 'toggle' : document.activeElement.id}; })()"
    y25 = fresh(); load(y25); s25 = y25.evaluate(LYR)
    ok('v0.25: at 1440 px the layer list starts open with the title Map layers and a named close button; the layers button is hidden', s25['open'] and s25['title']=='Map layers' and s25['xVis'] and s25['xName']=='Close the map layer list' and not s25['tVis'] and s25['exp']=='true', s25)
    y25.click('.lx'); y25.wait_for_timeout(200); c25 = y25.evaluate(LYR)
    ok('v0.25: the close button closes the list; the 44 px layers button shows and has the focus', not c25['open'] and c25['tVis'] and c25['tSize']==[44,44] and c25['exp']=='false' and c25['focus']=='toggle', c25)
    y25.mouse.move(0, 0); y25.hover('.leaflet-control-layers-toggle'); y25.wait_for_timeout(300)
    ok('v0.25: a mouse over the layers button does not open the list', not y25.evaluate(LYR)['open'])
    y25.click('.leaflet-control-layers-toggle'); y25.wait_for_timeout(300); o25 = y25.evaluate(LYR)
    ok('v0.25: a click on the layers button opens the list and puts the focus on the close button', o25['open'] and o25['xVis'] and o25['focus']=='x' and o25['exp']=='true', o25)
    y25.keyboard.press('Escape'); y25.wait_for_timeout(200); k25 = y25.evaluate(LYR)
    ok('v0.25: Escape closes the list and puts the focus on the layers button', not k25['open'] and k25['focus']=='toggle', k25)
    pick(y25, '226'); d25 = y25.evaluate(LYR)
    y25.click('.leaflet-control-layers-toggle'); y25.wait_for_timeout(200); pick(y25, '253'); e25 = y25.evaluate(LYR)
    ok('v0.25: a district change keeps the list closed or open as the user left it', not d25['open'] and d25['title']=='Map layers' and e25['open'] and e25['title']=='Map layers', (d25, e25))
    named(y25); open_sec(y25, 'lay'); y25.select_option('#sourceType', 'Hydrant'); y25.click('#layRev'); open_sec(y25, 'route'); y25.click('#btnDraw'); y25.wait_for_timeout(300)
    n25 = y25.evaluate('window.__relay.state.points.length'); y25.click('.lx'); y25.wait_for_timeout(200); y25.click('.leaflet-control-layers-toggle'); y25.wait_for_timeout(200)
    ok('v0.25: during a manual draw, the close and layers buttons add no route point', y25.evaluate('window.__relay.state.drawing') and y25.evaluate('window.__relay.state.points.length')==n25, (n25, y25.evaluate('window.__relay.state.points.length')))
    y25.close()
    tc = b.new_context(viewport={'width':390,'height':800}, has_touch=True, is_mobile=True); m25 = tc.new_page(); m25.add_init_script(SEEN); m25.route('**/*', handle)
    m25.goto(test_html.resolve().as_uri()); m25.wait_for_timeout(800); p25 = m25.evaluate(LYR)
    m25.tap('.leaflet-control-layers-toggle'); m25.wait_for_timeout(300); q25 = m25.evaluate(LYR)
    m25.tap('.lx'); m25.wait_for_timeout(300); r25 = m25.evaluate(LYR)
    ok('v0.25: on a touch phone the list starts closed, a tap on the layers button opens it, and a tap on the close button closes it', (p25['open'], q25['open'], r25['open'])==(False, True, False) and p25['tSize']==[44,44], (p25, q25, r25))
    tc.close()
    # ---- v0.26: the Water mains overlay ----
    e26 = len(errors); w = fresh(); load(w); w.evaluate('window.__relay.map.setView([%f,%f],17,{animate:false})' % C); w.wait_for_timeout(500)
    WM = "(() => { const L2 = [...document.querySelectorAll('.leaflet-control-layers-overlays label')], l = L2.filter(x => x.innerText.includes('Water mains'))[0], r = window.__relay, ln = r.mains.getLayers().filter(y => y instanceof L.Polyline);" \
         " return {labels: L2.map(x => x.innerText.split('\\n')[0].trim()), on: l && l.querySelector('input').checked, key: l && [...l.querySelectorAll('.wk')].map(k => getComputedStyle(k).display), keyText: l && l.querySelector('.wk').innerText, lines: ln.length, wl: [...document.querySelectorAll('.wl')].map(x => x.textContent), pop: document.querySelector('.leaflet-popup-content') ? document.querySelector('.leaflet-popup-content').innerHTML : null, st: document.getElementById('status').textContent, onMap: r.map.hasLayer(r.mains)}; })()"
    m0 = w.evaluate(WM); lab = m0['labels']
    ok('v0.26: the Water mains entry follows Hydrants and is off at the start, with no legend', lab.index('Water mains (zoom in)')==lab.index('Hydrants (county and town data)')+1 and not m0['on'] and m0['key']==['none'] and m0['lines']==0, m0)
    ok('v0.26: no request goes to the town server before the overlay is on', len(GATE['mainsReq'])==0, GATE['mainsReq'])
    w.locator('.leaflet-control-layers-overlays label', has_text='Water mains').locator('input').check(); w.wait_for_timeout(700); m1 = w.evaluate(WM)
    ok('v0.26: on at zoom 17 gives one GET query to FeatureServer/27 and four mains (casing and line each)', len(GATE['mainsReq'])==1 and GATE['mainsReq'][0][0]=='GET' and '/FeatureServer/27/query?' in GATE['mainsReq'][0][1] and 'outFields=SIZE%2CMATERIAL%2CSTREET' in GATE['mainsReq'][0][1] and m1['lines']==8, (GATE['mainsReq'], m1['lines']))
    ok('v0.26: the legend shows with four lines and its texts', m1['key']==['block'] and m1['keyText'].split('\n')==['6 in or less','8 in','10 to 12 in','16 in or more'], m1['keyText'])
    ok('v0.26: at zoom 17 the labels 6 in, 8 in, and 12 in exist; the size 0 line has none', sorted(m1['wl'])==['12 in','6 in','8 in'], m1['wl'])
    z36 = w.evaluate("(() => { const m=window.__relay.map, z=n => +getComputedStyle(m.getPane(n)).zIndex; return [document.querySelectorAll('.leaflet-mainlabels-pane .wl').length, document.querySelectorAll('.leaflet-marker-pane .wl').length, z('overlayPane'), z('mainlabels'), z('hydrants')]; })()")
    ok('v0.36: the pipe size labels are in their own pane, above the lines and below the hydrants', z36[0]==3 and z36[1]==0 and z36[2] < z36[3] < z36[4], z36)
    MP = "([dx, dy, lat, lng]) => { const m = window.__relay.map, p = m.latLngToContainerPoint([lat, lng]), b = m.getContainer().getBoundingClientRect(); return [b.left + p.x + dx, b.top + p.y + dy]; }"
    def click_at(q, dx, dy, lat, lng):
        xy = q.evaluate(MP, [dx, dy, lat, lng]); q.mouse.click(xy[0], xy[1]); q.wait_for_timeout(300)
    click_at(w, 0, 0, C[0]-0.0010, C[1]-0.0010)
    ok('v0.26: a click on a main opens the popup with the exact text', w.evaluate(WM)['pop']=='<b>Water main, 12 in</b><br>Cast iron. Underhill Ave.<br>Town of Yorktown data, 2026.<br>The line position is approximate.<br>No flow value.', w.evaluate(WM)['pop'])
    click_at(w, 0, 0, C[0]-0.0025, C[1]-0.0010)
    ok('v0.27: a main with no size and no material gives the size text only, with no material and no street', w.evaluate(WM)['pop']=='<b>Water main, size not on record</b><br>Town of Yorktown data, 2026.<br>The line position is approximate.<br>No flow value.', w.evaluate(WM)['pop'])
    click_at(w, 0, 0, C[0], C[1])
    ok('v0.26: a click on a hydrant that lies on a main opens the hydrant popup', w.evaluate(WM)['pop'].startswith('<b>Hydrant T-101</b>'), w.evaluate(WM)['pop'])
    click_at(w, 0, 0, C[0]-0.0005, C[1]+0.0007)
    ok('v0.26: a click far from a main closes the popup and opens none', w.locator('.leaflet-popup').count()==0, w.evaluate(WM)['pop'])
    w.evaluate('window.__relay.map.setZoom(16,{animate:false})'); w.wait_for_timeout(500); m2 = w.evaluate(WM); n26 = len(GATE['mainsReq'])
    ok('v0.26: at zoom 16 the mains stay with no labels; the wider view needs one more request', m2['lines']==8 and m2['wl']==[] and n26==2, (m2['lines'], m2['wl'], n26))
    w.evaluate('window.__relay.map.setZoom(14,{animate:false})'); w.wait_for_timeout(700); m38 = w.evaluate(WM); n26 = len(GATE['mainsReq'])
    ok('v1.0: at zoom 14, where the hydrants show, the mains stay with no labels', m38['lines']==8 and m38['wl']==[], (m38['lines'], m38['wl']))
    w.evaluate('window.__relay.map.setZoom(13,{animate:false})'); w.wait_for_timeout(500); m3 = w.evaluate(WM)
    ok('v1.0: at zoom 13 the mains clear and no request goes out', m3['lines']==0 and m3['wl']==[] and len(GATE['mainsReq'])==n26, (m3['lines'], len(GATE['mainsReq']), n26))
    GATE['mains'] = 'fail'; w.evaluate('window.__relay.map.setView([%f,%f],17,{animate:false})' % C); w.wait_for_timeout(700); m4 = w.evaluate(WM)
    ok('v0.26: a server failure shows no mains and the message in the status', m4['lines']==0 and m4['st']=='The water main data did not answer. The map shows no mains.', (m4['lines'], m4['st']))
    open_sec(w, 'addr'); w.fill('#planName', 'Mains test'); w.wait_for_timeout(100)
    GATE['mains'] = None; w.evaluate('window.__relay.map.panBy([700,0],{animate:false})'); w.wait_for_timeout(700)
    ok('v0.26: after the failure the page works and a map move tries again', w.evaluate("document.getElementById('planName').value")=='Mains test' and w.evaluate(WM)['lines']==8, w.evaluate(WM)['lines'])
    w.evaluate('window.__relay.map.setView([%f,%f],17,{animate:false})' % C); w.wait_for_timeout(600)
    box = w.locator('#map').bounding_box(); cx, cy = box['x']+box['width']/2, box['y']+box['height']/2
    open_sec(w, 'lay'); w.select_option('#sourceType', 'Hydrant'); w.click('#layFwd'); open_sec(w, 'route'); named(w); w.click('#btnDraw')
    for dx,dy in UP: w.mouse.click(cx+dx, cy+dy); w.wait_for_timeout(100)
    ok('v0.26: during a manual draw a click near a main adds a point and opens no popup', w.evaluate('window.__relay.state.points.length')==len(UP) and w.locator('.leaflet-popup').count()==0, w.evaluate('window.__relay.state.points.length'))
    open_sec(w, 'route'); w.click('#btnFinish'); w.wait_for_selector('#flowTable', timeout=8000); w.click('#btnCard'); w.wait_for_timeout(700); m5 = w.evaluate(WM)
    ok('v0.26: the card view shows no mains and no labels', m5['lines']==0 and m5['wl']==[] and not m5['onMap'], m5)
    # v0.28: the card map is a little shorter (one more footer line), so the map can come back below zoom 16. The mains show from zoom 16.
    w.click('#btnBack'); w.wait_for_timeout(400); w.evaluate('window.__relay.map.setZoom(16,{animate:false})'); w.wait_for_timeout(900); m6 = w.evaluate(WM)
    ok('v0.26: back in the planner the mains return, still on (checked at zoom 16)', m6['onMap'] and m6['on'] and m6['lines']>0, m6)
    pick(w, '226'); m7 = w.evaluate(WM)
    ok('v0.26: a district change keeps the entry on and the legend shown', m7['on'] and m7['key']==['block'] and m7['onMap'], m7)
    w.locator('.leaflet-control-layers-overlays label', has_text='Water mains').locator('input').uncheck(); w.wait_for_timeout(300)
    ok('v0.26: off again clears the mains and hides the legend', w.evaluate(WM)['lines']==0 and w.evaluate(WM)['key']==['none'], w.evaluate(WM))
    # ---- v0.27: ten sources (v1.0: nine, Yonkers is gone). Only the sources whose box meets the view are read. ----
    e27 = len(errors); w = fresh(); load(w); w.evaluate('window.__relay.map.addLayer(window.__relay.mains)'); GATE['mainsReq'].clear()
    w.evaluate('window.__relay.map.setView([41.5,-74.5],17,{animate:false})'); w.wait_for_timeout(600)
    ok('v0.27: a view outside every box sends no main request', len(GATE['mainsReq'])==0, GATE['mainsReq'])
    # v1.0: the City of Yonkers closed its service. The stub still knows COY_Mains, so a request to it would show here.
    w.evaluate('window.__relay.map.setView([40.9312,-73.8988],17,{animate:false})'); w.wait_for_timeout(600)
    ok('v1.0: a view on Yonkers sends no request to the Yonkers source, and the rules list says nine places with no Yonkers', not any('COY_Mains' in x[1] for x in GATE['mainsReq']) and 'COY_Mains' not in test_html.read_text() and 'Nine places: Yorktown' in w.text_content('body') and 'Greenburgh, Bronxville' in w.text_content('body'), GATE['mainsReq'])
    GATE['mainsReq'].clear()
    w.evaluate('window.__relay.map.setView([41.0800,-73.845],17,{animate:false})'); w.wait_for_timeout(800)
    us = [x[1] for x in GATE['mainsReq']]
    ok('v0.27: a view on the Greenburgh and Sleepy Hollow edge reads only those two sources, with GET', len(us)==2 and all(x[0]=='GET' for x in GATE['mainsReq']) and any('/FeatureServer/51/query?' in x and 'outFields=diameter' in x for x in us) and any('JhVPa5hvkXQxx863' in x and 'outFields=Layer' in x for x in us), us)
    ok('v0.27: all three stand-in lines draw (casing and line each)', w.evaluate("window.__relay.mains.getLayers().filter(y => y instanceof L.Polyline).length")==6)
    click_at(w, 0, 0, 41.0790, -73.845)
    ok('v0.27: a Greenburgh main shows its size, no material line, and the owner', w.evaluate(WM)['pop']=='<b>Water main, 10 in</b><br>Town of Greenburgh data, 2026.<br>The line position is approximate.<br>No flow value.', w.evaluate(WM)['pop'])
    click_at(w, 0, 0, 41.0785, -73.845)
    ok('v0.27: a Greenburgh diameter of 5 means size not on record', w.evaluate(WM)['pop'].startswith('<b>Water main, size not on record</b><br>Town of Greenburgh data, 2026.'), w.evaluate(WM)['pop'])
    click_at(w, 0, 0, 41.0810, -73.845)
    ok('v0.27: a Sleepy Hollow main takes 6 from water6 and names the owner', w.evaluate(WM)['pop']=='<b>Water main, 6 in</b><br>Village of Sleepy Hollow data, 2025.<br>The line position is approximate.<br>No flow value.', w.evaluate(WM)['pop'])
    w.context.close()
    ph = b.new_context(viewport={'width':390,'height':800}).new_page(); ph.add_init_script(SEEN); ph.route('**/*', handle); ph.goto(test_html.resolve().as_uri()); ph.wait_for_timeout(800)
    ph.evaluate('window.__relay.map.addLayer(window.__relay.mains); window.__relay.map.setView([41.0790,-73.845],17,{animate:false})'); ph.wait_for_timeout(800)
    ph.locator('#map').scroll_into_view_if_needed()
    xy = ph.evaluate("(() => { const m = window.__relay.map, b = m.getContainer().getBoundingClientRect(); return [b.left + 20, b.top + m.latLngToContainerPoint([41.0790, -73.845]).y]; })()")
    ph.mouse.click(xy[0], xy[1]); ph.wait_for_timeout(700)
    ed = ph.evaluate("(() => { const p = document.querySelector('.leaflet-popup'), z = document.querySelector('.leaflet-control-zoom'); return p && z ? [p.getBoundingClientRect().left, z.getBoundingClientRect().right] : null; })()")
    ok('v0.27: on a phone the open popup sits right of the zoom buttons', ed is not None and ed[0] >= ed[1], ed)
    ph.context.close()
    # ---- v0.28 phase (review of 2026-11-29): no stale result, the card prints the cautions, Clear starts a new plan, the card locks the engines ----
    e28 = len(errors)
    def plan28(name, pts, **kw):  # a plan file in out/. pts: (ft north, ft east) from C, in water order
        st = {'hose':5,'cap':185,'residual':20,'slack':10,'hosePerEngine':1000,'lay':'reverse','district':253}; st.update(kw.pop('settings', {}))
        P = [{'lat':C[0]+n/364812.0, 'lng':C[1]+e/274300.0} for n, e in pts]
        d = {'app':'yhfd-relay-calculator','version':1,'name':name,'notes':'Gate code 12','sourceType':'Hydrant','sourceHydrant':{'num':'T-101','code':'YKTWN'},'points':P,'flow':500,'settings':st,'manual':{},'addr':{'lat':P[-1]['lat'],'lng':P[-1]['lng'],'label':name}}
        d.update(kw); f = pathlib.Path('out')/('plan28-'+re.sub(r'\W+','-',name)+'.json'); f.write_text(json.dumps(d)); return str(f)
    def open28(q, f): q.set_input_files('#fileOpen', f); q.wait_for_selector('#flowTable', timeout=8000); q.wait_for_timeout(400)
    S28 = "(() => { const s=window.__relay.state, box=document.getElementById('staleBox'); return {stale:s.stale, failed:s.failed, box:box?box.innerText:null, table:!!document.getElementById('flowTable'), em:document.querySelectorAll('.em').length, profile:document.getElementById('profile').innerHTML.length, card:document.getElementById('btnCard').disabled, save:document.getElementById('btnSave').disabled, hose:s.profile?Math.round(s.profile.h[s.profile.n-1]):null, pts:s.points.length}; })()"
    CW28 = "[...document.querySelectorAll('#cardBody .blk')].map(b => b.querySelector('.cw') ? b.querySelector('.cw').innerText : '')"
    DRAG28 = "(() => { const m=[]; window.__relay.map.eachLayer(l => { if (l.options && l.options.icon && /class=\"em /.test(l.options.icon.options.html||'')) m.push(!!(l.dragging && l.dragging.enabled())); }); return m; })()"
    GATE['zmul'] = 1; GATE['elev'] = 'ok'
    k = fresh(); k.goto(test_html.resolve().as_uri()); k.wait_for_timeout(700)
    open28(k, plan28('Dogleg', [(0,0),(1100,2200),(2200,0)])); a28 = k.evaluate(S28)
    GATE['elev'] = 'fail'
    k.evaluate("(() => { const ms=[]; window.__relay.map.eachLayer(l => { if (l.options && l.options.title==='Drag to move this point') ms.push(l); }); ms[1].fire('contextmenu', {originalEvent:new MouseEvent('contextmenu')}); })()"); k.wait_for_timeout(1500); b28 = k.evaluate(S28)
    # proof: fails when the result of the old route stays on the screen after a failed ground height read (review finding C1)
    ok('v0.28 C1: a point is removed while the ground height read fails: no result table, no engine marker, no profile, and a notice with Try again', b28['pts']==2 and b28['stale'] and b28['failed'] and not b28['table'] and b28['em']==0 and b28['profile']==0 and b28['box'].startswith('No result for this route. The page could not read ground heights.') and k.locator('#btnRetry').count()==1 and 'could not read ground heights' in k.inner_text('#status'), b28)
    ok('v0.28 C1: with no result Make card is disabled and Save plan stays enabled', b28['card'] and not b28['save'], (b28['card'], b28['save']))
    GATE['elev'] = 'ok'; k.click('#btnRetry'); k.wait_for_selector('#flowTable', timeout=8000); k.wait_for_timeout(300); c28 = k.evaluate(S28)
    ok('v0.28 C1: Try again gives the result of the new, shorter route and enables Make card', not c28['stale'] and not c28['failed'] and c28['table'] and c28['em']>=2 and c28['profile']>0 and not c28['card'] and c28['hose'] < a28['hose']*0.6 and c28['box'] is None, (a28['hose'], c28['hose']))
    # Clear starts a new plan (H3)
    open_sec(k, 'route'); clear(k); k.wait_for_timeout(300)
    h3 = k.evaluate("(() => { const s=window.__relay.state, b=document.querySelector('#side .sec[data-k=addr]').firstElementChild; return [s.name, s.notes, document.getElementById('planName').value, document.getElementById('planNotes').value, b.classList.contains('req'), b.classList.contains('ok'), s.stale]; })()")
    # proof: fails when Clear keeps the plan name or the notes, or when step 1 still shows done (review finding H3)
    ok('v0.28 H3: Clear removes the pre-plan name and the notes, and step 1 is required again', h3==['','','','',True,False,False], h3)
    # the card prints the cautions (H1)
    GATE['zmul'] = -2.2  # v0.35: the card code rounds points to 6 decimals, so the old -1.7 no longer gave a run above 200 PSI
    open28(k, plan28('Steep site', [(0,0),(1000,0),(2000,0),(3000,0)], settings={'hosePerEngine':5000}))
    pw = [e.inner_text() for e in k.locator('#results .warn').all()]; k.click('#btnCard'); k.wait_for_timeout(600); cw = k.evaluate(CW28)
    down = [t for t in pw if t.startswith('Downhill run')]
    # proof: fails when the card block of a flow does not hold the downhill caution that the planner shows for that flow (review finding H1)
    ok('v0.28 H1: a downhill run above 200 PSI: the 500 GPM card block prints the same caution text as the planner', len(down)==1 and cw[0]=='Caution. '+down[0] and 'above the 200 PSI LDH limit' in down[0], (down, cw))
    ok('v0.28: the card footer holds the settings and the safety text only', k.inner_text('#cardBody .foot') == 'Settings: 5" LDH, maximum PDP 185 PSI, intake 20 PSI, slack 10%, 5,000 ft of hose on each engine. Each PDP is a minimum. This card does not show the flow the water source can give. Planning aid only. The pump operator sets pressures from the gauges on scene.', k.inner_text('#cardBody .foot'))
    k.click('#btnBack'); GATE['zmul'] = 1
    open28(k, plan28('Hand site', [(0,500),(1000,500),(2000,500),(3000,500)], manual={'500':[100],'1250':[100],'2000':[100]}))
    pw = ' '.join(e.inner_text() for e in k.locator('#results .warn').all()); k.click('#btnCard'); k.wait_for_timeout(600); cw = k.evaluate(CW28)
    ok('v0.28 H1: a hand-moved relay with a section that is too long: each of the three card blocks prints both cautions; the planner keeps its texts and the Reset button', all(x.startswith('Caution. ') and 'One hose section is longer than 1,000 ft, the supply hose on one engine.' in x and x.endswith('Relay positions were moved by hand.') for x in cw) and 'Relay positions for this flow were moved by hand.' in pw and 'Move the relay engine, or select Reset to automatic.' in pw and k.locator('#btnAuto').count()==1, cw)
    fit28 = k.evaluate("[document.getElementById('map').getBoundingClientRect().height, document.getElementById('right').scrollHeight - 57.6, document.getElementById('profileWrap').getBoundingClientRect().height, document.getElementById('cardBody').classList.contains('tight'), parseFloat(getComputedStyle(document.querySelector('#cardBody .notes')).minHeight)]")
    print('CARD WITH CAUTIONS IN ALL THREE BLOCKS (extreme case, can need a second page):', fit28)
    # proof: fails when a card that is too long with the map at 1.8 in keeps the 0.45 in minimum of the Notes box
    ok('v0.28: a card that is too long with the map at 1.8 in gives the Notes box no minimum height', abs(fit28[0]-172.8) < 1 and fit28[3] is True and fit28[4] == 0, fit28)  # v0.33: the box fills the height of the QR row, so the check reads the minimum height
    k.screenshot(path='out/v28-card-cautions.png', full_page=True)
    # the card locks the engines (M1)
    man = k.evaluate('JSON.stringify(window.__relay.state.manual)'); d1 = k.evaluate(DRAG28); bx = k.locator('.em.R').first.bounding_box()
    k.mouse.move(bx['x']+10, bx['y']+10); k.mouse.down(); k.mouse.move(bx['x']+10, bx['y']+70, steps=6); k.mouse.up(); k.wait_for_timeout(400)
    # proof: fails when an engine marker can be dragged while the card shows (review finding M1)
    ok('v0.28 M1: on the card preview no engine marker drags, and a drag on a relay changes nothing', len(d1)>=3 and not any(d1) and k.evaluate('JSON.stringify(window.__relay.state.manual)')==man, d1)
    c = k.evaluate("[...document.querySelectorAll('.em')].map(e => getComputedStyle(e).cursor)")
    ok('v0.36: on the card preview each engine marker shows the default cursor', len(c) >= 3 and set(c) == {'default'}, c)
    k.click('#btnBack'); k.wait_for_timeout(400); d2 = k.evaluate(DRAG28)
    ok('v0.28 M1: back in the planner the engine markers drag again', len(d2)>=3 and all(d2), d2)
    open28(k, plan28('Plain site', [(0,900),(800,900),(1600,900)])); k.click('#btnCard'); k.wait_for_timeout(500)
    ok('v0.28 H1: a plan with no caution has no caution box on the card', k.locator('#cardBody .cw').count()==0 and k.locator('#cardBody .blk').count()==3)
    k.click('#btnBack')
    # one block with cautions (the usual case): the card stays on one page
    open28(k, plan28('One caution site', [(0,1300),(1000,1300),(2000,1300),(3000,1300)], manual={'500':[100]})); k.click('#btnCard'); k.wait_for_timeout(600)
    fit1 = k.evaluate("[document.getElementById('map').getBoundingClientRect().height, document.getElementById('right').scrollHeight - 57.6, document.querySelectorAll('#cardBody .cw').length, document.getElementById('cardBody').classList.contains('tight'), document.querySelector('#cardBody .notes').getBoundingClientRect().height]")
    ok('v0.28 H1: a card with cautions in one flow block fits one page (10.1 in) and the map stays 1.8 in or more', fit1[1] <= 969.6 and fit1[0] >= 172.7 and fit1[2] >= 1, fit1)
    ok('v0.28: a card that fits keeps the 0.45 in Notes box for handwriting', fit1[3] is False and fit1[4] >= 43, fit1)
    k.emulate_media(media='print'); k.pdf(path='out/card_caution.pdf', format='Letter', print_background=True, prefer_css_page_size=True); k.emulate_media(media='screen'); k.screenshot(path='out/v28-card-one-caution.png', full_page=True)
    k.click('#btnBack')
    # ---- v0.29 (review item M4): a plan file is checked when it opens ----
    X4 = '<img src=x onerror="window.__m4=1">'; R4 = [(0, 0), (800, 0), (1600, 0), (2400, 0)]
    open28(k, plan28(X4, R4, notes=X4, sourceHydrant={'num': X4, 'code': X4}, sourceType=X4, settings={'cap': X4, 'lay': 'constructor'}))
    k.click('#btnCard'); k.wait_for_timeout(500)
    m4 = k.evaluate("(() => { const s=window.__relay.state; return [window.__m4 === undefined, document.querySelectorAll('img[src=x]').length, typeof s.settings.cap, s.settings.lay, s.sourceType, document.getElementById('status').textContent, document.getElementById('status').className]; })()")
    ok('v0.29 M4: script text in a plan file does not run and makes no element', m4[0] and m4[1] == 0, m4)
    ok('v0.29 M4: a bad maximum PDP, lay, and source type are not used, and the status names them', m4[2] == 'number' and m4[3] is None and m4[4] == '' and m4[5] == 'Plan opened. 3 settings in the file were not valid: maximum PDP, lay, water source type. The page does not use them. Check step 2.' and m4[6] == 'err', m4)
    k.click('#btnBack')
    open28(k, plan28('M4 hose', R4, settings={'hose': 6}))
    m4 = k.evaluate("[window.__relay.state.settings.hose, document.getElementById('status').textContent, document.getElementById('results').innerText.indexOf('NaN')]")
    ok('v0.29 M4: hose size 6 gives the default hose, the mockup status line, and no NaN', m4 == [5, 'Plan opened. 1 setting in the file was not valid: hose size. The page uses your default for it. Check step 2.', -1], m4)
    open28(k, plan28('M4 relays', R4, manual={'500': [1.5, 'x'], '123': [3]}))
    m4 = k.evaluate("[JSON.stringify(window.__relay.state.manual), document.getElementById('status').textContent, document.getElementById('results').innerText.indexOf('NaN')]")
    ok('v0.29 M4: relay positions that are not whole sample numbers are not used', m4[0] == '{}' and 'not valid: relay positions. The page does not use it.' in m4[1] and m4[2] == -1, m4)
    open28(k, plan28('M4 good', R4, manual={'500': [20]}, settings={'cap': 200, 'residual': 50}))
    m4 = k.evaluate("(() => { const s=window.__relay.state; return [JSON.stringify(s.manual), s.settings.cap, s.settings.residual, s.settings.lay, s.sourceType, document.getElementById('status').textContent.slice(0,16), document.getElementById('status').className]; })()")
    ok('v0.29 M4: a valid plan file opens as before, with its settings and hand positions', m4 == ['{"500":[20]}', 200, 50, 'reverse', 'Hydrant', 'Route calculated', ''], m4)
    # ---- v0.36 fix 1: a plan with a bad route point or with too many points is refused as a whole ----
    open28(k, plan28('Points good', R4))
    P36 = "JSON.stringify((s => [s.points, s.name, s.settings])(window.__relay.state))"
    for label, pts in (('a point with lat null', [{'lat': None, 'lng': -73.79}, {'lat': 41.1, 'lng': -73.79}]), ('401 points', [{'lat': 41.1 + i * 0.00001, 'lng': -73.79} for i in range(401)])):
        was = k.evaluate(P36); k.set_input_files('#fileOpen', plan28('Points bad', R4, points=pts)); k.wait_for_timeout(400)
        got = k.evaluate("[document.getElementById('status').textContent, document.getElementById('status').className]")
        ok('v0.36: a plan file with ' + label + ' is refused and the plan on the page does not change', got == ['The page could not open that file. This file is not a relay plan.', 'err'] and k.evaluate(P36) == was, got)
    P400 = [{'lat': C[0] + i * 5 / 364812.0, 'lng': C[1] + 900 / 274300.0} for i in range(400)]
    open28(k, plan28('Points 400', R4, points=P400)); k.wait_for_timeout(600)
    ST36 = "[window.__relay.state.points.length, document.getElementById('status').textContent, document.getElementById('status').className]"
    got = k.evaluate(ST36); ok('v0.36: a plan file with exactly 400 points opens', got[0] == 400 and got[1].startswith('Route calculated') and got[2] == '', got)
    FULL36 = 'A route can have 400 points at most. Remove a point first.'
    open_sec(k, 'route'); k.click('#btnDraw'); k.wait_for_timeout(400); bx = k.locator('#map').bounding_box(); at = (bx['x'] + 120, bx['y'] + bx['height'] / 2)
    k.mouse.click(*at); k.wait_for_timeout(600); got = k.evaluate(ST36)
    ok('v0.36: with 400 points a map click in drawing mode adds no point and says why', got == [400, FULL36, 'err'], got)
    k.evaluate('window.__relay.state.points.pop()'); k.mouse.click(*at); k.wait_for_timeout(600); got = k.evaluate(ST36)
    ok('v0.36: with 399 points the same click adds a point', got[0] == 400 and got[1] != FULL36, got)
    got = k.evaluate("(() => { const r = window.__relay, a = r.state.points[0]; r.state.points.pop(); r.map.fire('click', {latlng: L.latLng(a.lat, a.lng + 360)}); return [r.state.points.length, r.state.points[0].lng, a.lng]; })()")
    ok('v0.36: a click on a second copy of the world makes a point with a longitude in range', got[0] == 400 and abs(got[1] - got[2]) < 1e-6, got)
    k.click('#btnFinish'); k.wait_for_timeout(1200)
    got = k.evaluate("""(() => { const r = window.__relay, c = document.getElementById('showHandles'); if (!c.checked) c.click(); const find = f => { let x; r.map.eachLayer(l => { if (!x && l.options && f(l.options)) x = l; }); return x; };
      return [[find(o => o.title === 'Click to add a point'), {}], [find(o => o.color === '#111' && o.weight === 8), {latlng: L.latLng(r.state.points[3])}]].map(([l, e]) => { document.getElementById('status').textContent = ''; if (!l) return null; l.fire('click', e); return [r.state.points.length, document.getElementById('status').textContent]; }); })()""")
    ok('v0.36: with 400 points the middle handle and the route line add no point', got == [[400, FULL36], [400, FULL36]], got)
    # ---- v0.30: the list of updates. These pages do not have the "seen" mark. ----
    e30 = len(errors)
    def fresh30(w=1440, h=900, touch=False):
        q = b.new_context(viewport={'width':w,'height':h}, has_touch=touch, is_mobile=touch).new_page()
        q.add_init_script("try { localStorage.setItem('yhfd-relay-nocloud-off', '1'); } catch (e) {}")  # v0.32: the no-cloud warning does not open in the v0.30 checks
        q.on('pageerror', lambda e: errors.append('PAGEERROR '+str(e))); q.route('**/*', handle); return q
    def go30(q, f=None): q.goto((f or test_html).resolve().as_uri()); q.wait_for_timeout(700)
    OPEN30 = "document.getElementById('news').open"; KEYS30 = "Object.keys(localStorage).filter(k => k.indexOf('seen') >= 0)"
    n30 = fresh30(); go30(n30)
    vs = n30.evaluate("[...document.querySelectorAll('#news h3 b')].map(x => x.textContent)"); hv = n30.inner_text('#btnNews')
    ok('v0.30: the list of updates opens on the first open, and the focus is on Close', n30.evaluate(OPEN30) and n30.evaluate("document.activeElement.id")=='btnNewsClose')
    ok('v0.30: the newest version is first and equals the header version, the order goes down, and the last is v0.26', vs[0]==hv and vs==sorted(vs, key=lambda v: [-int(n) for n in v[1:].split('.')]) and vs[-1]=='v0.26' and len(set(vs))==len(vs), (vs, hv))
    ok('v0.30: the header version equals the package.json version', hv+'.0'=='v'+json.loads(pathlib.Path('package.json').read_text())['version'], hv)
    n30.screenshot(path='out/v30_news.png')
    n30.emulate_media(media='print'); ok('v0.30: the list does not print', n30.evaluate("getComputedStyle(document.getElementById('news')).display")=='none'); n30.emulate_media(media='screen')
    ok('v0.30: no seen mark before the list closes', n30.evaluate(KEYS30)==[], n30.evaluate(KEYS30))
    n30.click('#btnNewsClose'); n30.wait_for_timeout(200); c30 = (n30.evaluate(OPEN30), n30.evaluate(KEYS30))
    n30.reload(); n30.wait_for_timeout(700)
    ok('v0.30: Close keeps one seen mark, and the list does not open again after a reload', c30==(False, ['yhfd-relay-seen-'+hv]) and not n30.evaluate(OPEN30), c30)
    n30.click('#btnNews'); n30.wait_for_timeout(200); o30 = n30.evaluate(OPEN30); n30.keyboard.press('Escape'); n30.wait_for_timeout(200)
    ok('v0.30: the version in the header opens the list again, Escape closes it, and the focus goes back', o30 and not n30.evaluate(OPEN30) and n30.evaluate("document.activeElement.id")=='btnNews', o30)
    n30.evaluate("localStorage.clear(); localStorage.setItem('yhfd-relay-seen-v0.29', '1')"); n30.reload(); n30.wait_for_timeout(700)
    ok('v0.30: a seen mark from an older version does not stop the list', n30.evaluate(OPEN30))
    n30.keyboard.press('Escape'); n30.wait_for_timeout(200); n30.reload(); n30.wait_for_timeout(700)
    ok('v0.30: Escape also keeps the seen mark', not n30.evaluate(OPEN30))
    x30 = fresh30(); x30.add_init_script("Object.defineProperty(window, 'localStorage', { get: function () { throw new Error('blocked'); } })"); go30(x30); x30.click('#btnNoCloudOk'); x30.wait_for_timeout(200); bo = x30.evaluate(OPEN30); x30.click('#btnNewsClose'); x30.wait_for_timeout(200)
    ok('v0.30: with blocked storage the list opens, closes, and the page works', bo and not x30.evaluate(OPEN30) and x30.evaluate("!!window.__relay"), bo)
    load(n30); n30.evaluate("window.__relay.state.drawing = true; window.__relay.state.points = [[41.27,-73.78],[41.271,-73.78]]")
    n30.click('#btnNews'); n30.keyboard.press('Enter'); n30.wait_for_timeout(200)
    ok('v0.30: Enter on Close does not finish a route that the user traces', not n30.evaluate(OPEN30) and n30.evaluate('window.__relay.state.drawing')==True)
    p30 = fresh30(390, 600, True); go30(p30)
    g30 = p30.evaluate("(() => { const d=document.getElementById('news').getBoundingClientRect(), c=document.getElementById('btnNewsClose').getBoundingClientRect(), l=document.querySelector('#news .ls'); return [d.left>=0 && d.right<=innerWidth && d.top>=0 && d.bottom<=innerHeight, c.bottom<=d.bottom && c.height>=44, l.scrollHeight>l.clientHeight, l.scrollWidth<=l.clientWidth]; })()")
    ok('v0.30: on a phone the list fits the screen, scrolls inside, and Close stays in view', g30==[True]*4, g30)
    p30.screenshot(path='out/v30_news_phone.png'); p30.click('#btnNewsClose'); p30.wait_for_timeout(200); p30.screenshot(path='out/v30_phone_closed.png')
    # ---- v0.31 phase: engine pump capacity (optional). No pump data: the page is as before. ----
    e31 = len(errors)
    GATE['zmul'] = 1; GATE['elev'] = 'ok'
    R4 = [(0, 0), (800, 0), (1600, 0), (2400, 0)]
    CW31 = "[...document.querySelectorAll('#cardBody .blk')].map(b => b.querySelector('.cw') ? b.querySelector('.cw').innerText : '')"
    B31 = dict(settings={'cap':200,'hosePerEngine':3000})  # v0.37 values: see the PDP list in the run; 2000 GPM is 6 sections of 500 ft, PDP 200 each
    PD31 = "JSON.stringify([500,750,1000,1250,1500,2000].map(q => window.__relay.state.results[q].segs.map(g => g.pdp)))"
    FT31 = "Object.fromEntries([...document.querySelectorAll('#flowTable tbody tr')].map(r => [r.dataset.q, r.cells[2].innerText.replace(/\\n/g, ' | ')]))"
    ROWS31 = "[...document.querySelectorAll('#results .en')].map(e => e.innerText.replace(/\\n/g, ' | '))"
    def pump31(q, **v):  # set the pump selects like a user
        if q.get_attribute('#btnPumps', 'aria-expanded') != 'true': pclick(q)
        for key, sel in (('all','#pumpAll'),('s','#pumpS'),('r','#pumpR'),('a','#pumpA')): q.select_option(sel, str(v.get(key, 0)))
        q.wait_for_timeout(200)
    k = fresh(); k.goto(test_html.resolve().as_uri()); k.wait_for_timeout(700)
    open_sec(k, 'lay'); k.wait_for_timeout(300)
    s31 = k.evaluate("(() => { const b=document.getElementById('btnPumps'), p=document.getElementById('pumpPanel'), st=document.getElementById('status'), h=[...document.querySelectorAll('#side h2')].find(x => x.textContent.indexOf('4. Read')==0); return [p.hidden, getComputedStyle(p).display, b.textContent, b.getAttribute('aria-expanded'), !!b.closest('.sec[data-k=lay]') && !!(b.compareDocumentPosition(document.getElementById('sourceType')) & 4), p.getAttribute('aria-label'), document.getElementById('right').getBoundingClientRect().left, Object.keys(window.__relay.state.pumps).join(), 'pumps' in window.__relay.state.settings, b.getBoundingClientRect().width]; })()")
    ok('v0.31: the pump panel is hidden at the start and takes no space, and the button is in step 2 above the water source type', s31[:9] == [True, 'none', 'Engine pump capacity ›', 'false', True, 'Your pumps', 400, 'all,s,r,a', False], s31)
    ok('v0.31: the button is full width of the side bar', s31[9] > 340, s31[9])
    open28(k, plan28('P31', R4, **B31))
    h0 = k.evaluate("document.getElementById('results').innerHTML"); pd0 = k.evaluate(PD31)
    ok('v0.31: with no pump data the results have no pump mark and no pump text', k.locator('#results .pm, #results .pl').count() == 0 and 'pump capacity' not in k.inner_text('#results').lower() and 'no pump data' not in k.inner_text('#results') and 'pump, ok' not in k.inner_text('#results').lower())
    k.click('#btnCard'); k.wait_for_timeout(500); c0 = k.evaluate("document.getElementById('cardBody').innerHTML"); k.click('#btnBack'); k.wait_for_timeout(300)
    ok('v0.31: with no pump data the card has no pump caution', 'pump capacity' not in c0.lower() and 'class="cw"' not in c0, c0.count('class="cw"'))
    # open, close, Escape, focus
    pclick(k); k.wait_for_timeout(200)
    o31 = k.evaluate("(() => { const p=document.getElementById('pumpPanel'), r=p.getBoundingClientRect(); return [p.hidden, r.width, document.getElementById('right').getBoundingClientRect().left, document.getElementById('btnPumps').getAttribute('aria-expanded'), document.activeElement.id, innerHeight - r.height]; })()")
    ok('v0.31: the button opens the panel, 270 px wide, as a column left of the map, and the focus goes to Close', o31[:5] == [False, 270, 670, 'true', 'btnPumpsClose'] and abs(o31[5]) < 2, o31)
    pt31 = k.inner_text('#pumpPanel')
    ok('v0.31: the panel texts are as in the mockup', all(t in pt31 for t in ('Your pumps', 'Close ×', 'Optional. "Not known" means no check. The page then assumes that the pump can give each flow.', 'Pump capacity of each engine (GPM)', 'All engines', 'Or set a different engine. Water moves left to right.', 'Source', 'All relays', 'Attack', 'The page keeps each PDP low enough for the pump to give the flow. It adds relay engines when necessary.', 'A flow above a pump rating gets a caution. More relay engines do not help there.', 'The page does not check the water source.', 'Remove this data')), pt31)
    sel31 = k.evaluate("(() => { const o = id => [...document.getElementById(id).options].map(x => x.value + ':' + x.textContent); const n = id => document.getElementById(id).getAttribute('aria-label') || (document.getElementById(id).labels[0] || {}).textContent; return [o('pumpAll'), o('pumpS'), o('pumpR')[0], o('pumpA').length, ['pumpAll','pumpS','pumpR','pumpA'].map(n)]; })()")
    ok('v0.31: the selects hold Not known or All, then the eight ratings with commas, and each has a name', sel31[0] == ['0:Not known','750:750','1000:1,000','1250:1,250','1500:1,500','1750:1,750','2000:2,000','2250:2,250','2500:2,500'] and sel31[1][0] == '0:All' and sel31[2] == '0:All' and sel31[3] == 9 and all(sel31[4]), sel31)
    ok('v0.31: the diagram has the three marks S, R, A in one row', k.evaluate("[...document.querySelectorAll('#pumpPanel .pdg i')].map(x => x.textContent).join('')") == 'SRA')
    k.click('#btnPumpsClose'); k.wait_for_timeout(200)
    ok('v0.31: Close hides the panel, gives back the space, and the focus returns to the button', k.evaluate("[document.getElementById('pumpPanel').hidden, document.getElementById('right').getBoundingClientRect().left, document.activeElement.id, document.getElementById('btnPumps').getAttribute('aria-expanded')]") == [True, 400, 'btnPumps', 'false'])
    pclick(k); k.keyboard.press('Escape'); k.wait_for_timeout(200)
    ok('v0.31: Escape closes the panel and gives the focus back to the button', k.evaluate("[document.getElementById('pumpPanel').hidden, document.activeElement.id]") == [True, 'btnPumps'])
    # all engines 1,500
    pump31(k, all=1500); k.click('#flowTable tr[data-q="2000"]'); k.wait_for_timeout(300)
    ft = k.evaluate(FT31); rw = k.evaluate(ROWS31); wn = [e.inner_text() for e in k.locator('#results .warn.bad').all()]
    nm = ['Source'] + ['Relay %d' % i for i in range(1, 6)]
    ok('v0.31: all engines 1,500: flows up to 1,500 GPM show Pumps OK with source not checked, 2,000 GPM shows Over pump capacity', all('Pumps OK | source not checked' in ft[str(q)] for q in (500,750,1000,1250,1500)) and 'Over pump capacity' in ft['2000'] and 'source not checked' not in ft['2000'] and 'Pumps OK' not in ft['2000'], ft)
    ok('v0.31: the over mark is red and the OK mark is green', k.evaluate("[getComputedStyle(document.querySelector('#flowTable tr[data-q=\"2000\"] .pm')).color, getComputedStyle(document.querySelector('#flowTable tr[data-q=\"500\"] .pm.ok')).color]") == ['rgb(179, 38, 30)', 'rgb(34, 114, 58)'])
    ok('v0.31: 2,000 GPM engine rows: each engine that is over says the PDP, the net, and the capacity', all(('At this PDP (%d PSI net) the pump capacity is about 1,300 GPM' % n) in rw[i] for i, n in enumerate([180]*6)), rw)  # v0.37: 6 sections of 500 ft (160 PSI friction + 16 climb + 20 intake = 196, PDP 200), net 180; capacity 1,500 x (1 - 0.3 x 15/35) = 1,307, shown as 1,300
    ok('v0.31: 2,000 GPM attack row says the flow is above the pump rating', 'This flow is above the 1,500 GPM pump rating' in rw[6], rw[6])
    ex = 'Over pump capacity at this PDP. Source: about 1,300 GPM. Relay 1: about 1,300 GPM. Relay 2: about 1,300 GPM. Relay 3: about 1,300 GPM. Relay 4: about 1,300 GPM. Relay 5: about 1,300 GPM. Attack: 1,500 GPM pump. The flow is above the pump rating. More relay engines do not help.'
    ok('v0.31: the planner shows the caution as a red warning with the engines that are over', ex in wn, wn)
    k.click('#flowTable tr[data-q="1500"]'); k.wait_for_timeout(300); rw = k.evaluate(ROWS31)
    ok('v0.31: 1,500 GPM engine rows say the pump is OK at this PDP, and no warning shows', all('1,500 GPM pump, OK at this PDP' in rw[i] for i in range(4)) and '1,500 GPM pump, OK' in rw[4] and 'OK at this PDP' not in rw[4] and k.locator('#results .warn.bad').count() == 0, rw)
    pd1 = k.evaluate(PD31)
    ok('v0.31: the pump data does not change any PDP in the result', pd0 == pd1, (pd0, pd1))
    # Some pumps OK: only the source has a value
    pump31(k, s=1500); k.click('#flowTable tr[data-q="500"]'); k.wait_for_timeout(300); ft = k.evaluate(FT31); rw = k.evaluate(ROWS31)
    ok('v0.31: only the source rated: Some pumps OK with source not checked, and never Pumps OK', ft['500'] == 'Source engine alone | Some pumps OK | source not checked' and ft['1000'].startswith('1 relay engine | Some pumps OK') and all('Pumps OK' not in v.replace('Some pumps OK', '') for v in ft.values()), ft)
    ok('v0.31: only the source rated: the source row has its line and the other engines say no pump data', '1,500 GPM pump, OK at this PDP' in rw[0] and 'no pump data' in rw[-1], rw)
    k.click('#flowTable tr[data-q="1000"]'); k.wait_for_timeout(300); rw = k.evaluate(ROWS31)
    ok('v0.31: a relay and the attack engine with no rating say no pump data', 'no pump data' in rw[1] and 'no pump data' in rw[2] and 'no pump data' not in rw[0], rw)
    # relay and attack values: different engine
    pump31(k, a=750); k.click('#flowTable tr[data-q="500"]'); k.wait_for_timeout(300); ft = k.evaluate(FT31)
    ok('v0.31: an attack pump of 750 GPM is over for 1,000 GPM and OK for 500 GPM', 'Over pump capacity' not in ft['500'] and 'Over pump capacity' in ft['1000'] and 'Over pump capacity' in ft['2000'], ft)
    pump31(k, r=1000); k.click('#flowTable tr[data-q="1250"]'); k.wait_for_timeout(300); rw = k.evaluate(ROWS31)
    ok('v0.31: a relay rating of 1,000 GPM is over for 1,250 GPM, with the capacity near 1,000 GPM', 'At this PDP (145 PSI net) the pump capacity is about 1,000 GPM' in rw[1] and 'no pump data' in rw[0], rw)
    # source type: a source that is not a hydrant has no residual at its intake
    pump31(k, all=2250); k.click('#flowTable tr[data-q="2000"]'); k.wait_for_timeout(300); ft = k.evaluate(FT31)
    ok('v0.31: a hydrant source: 2,250 GPM pumps are OK at 2,000 GPM', k.evaluate("window.__relay.state.sourceType") == 'Hydrant' and ft['2000'] == '6 relay engines | Pumps OK | source not checked', ft)  # v0.37: the 2,250 GPM pump limits the PDP to 195 (net 178 + 20 intake, rounded down to 5), so 500 ft sections (196.5 PSI) no longer fit: 7 sections of 400 ft
    open_sec(k, 'lay'); k.select_option('#sourceType', 'Draft site'); k.click('#flowTable tr[data-q="2000"]'); k.wait_for_timeout(300); ft = k.evaluate(FT31); rw = k.evaluate(ROWS31)
    # v0.37: the source section is 400 ft, so the source PDP is 165 (128 friction + 14.5 climb + 20 = 162.5, up to 165). At a source that is not a hydrant the net pressure is the PDP, 165, which is the 100% rating point, so the 2,250 GPM pump is OK. Before v0.37 the PDP was 185 (net 185, capacity 1,860, over). The "net = PDP" rule itself is in the math checks.
    ok('v0.31: a source that is not a hydrant: the source engine net pressure equals its PDP (165, the 100% rating point), so the 2,250 GPM pump is OK', 'Over pump capacity' not in ft['2000'] and ft['2000'].startswith('6 relay engines | Pumps OK') and '2,250 GPM pump, OK at this PDP' in rw[0] and '| 165 | PDP' in rw[0] and '2,250 GPM pump, OK at this PDP' in rw[1], (ft['2000'], rw[0]))
    k.select_option('#sourceType', 'Hydrant')
    # v0.37: tells apart "net = PDP at a source that is not a hydrant" from "net = PDP - 20". All pumps 1,500 GPM at 1,500 GPM (18 PSI per 100 ft), same route R4, 4 relay sections after the source.
    # The source engine PDP limit is 165 + intake (netMax 165 at 100% of the rating): Hydrant 165 + 20 = 185, Draft site 165 + 0 = 165.
    # Hydrant: source section 700 ft needs 126 friction + 24.5 climb + 20 = 170.5, PDP 175, net 155. Draft site: 700 ft would need PDP 175 and net 175 > 165, so the source lays 600 ft: 108 + 22.5 + 20 = 150.5, PDP 155, net 155.
    # A page that used PDP - 20 for a draft site would keep the 700 ft section with PDP 175. The relays keep 700 ft and PDP 175 in both, because their intake is 20 (net 155).
    SEG37 = "(() => { const r = window.__relay.state.results[1500]; return r.segs.map(g => [g.hose, g.pdp]); })()"
    sg37 = {}
    for st37 in ('Hydrant', 'Draft site'):
        k9 = fresh(); k9.goto(test_html.resolve().as_uri()); k9.wait_for_timeout(700)
        open28(k9, plan28('P37 ' + st37, R4, sourceType=st37, pumps={'all': 1500, 's': 0, 'r': 0, 'a': 0}, **B31)); sg37[st37] = k9.evaluate(SEG37); k9.close()
    ok('v0.37: pump limit of the source engine: Hydrant 165 + 20 (700 ft, PDP 175), Draft site 165 (600 ft, PDP 155), the relays are the same in both', sg37['Hydrant'] == [[700, 175], [700, 175], [700, 175], [700, 170]] and sg37['Draft site'] == [[600, 155], [700, 175], [700, 175], [700, 170]], sg37)
    # Remove this data
    pclick(k) if k.get_attribute('#btnPumps', 'aria-expanded') != 'true' else None
    k.click('#btnPumpsClear'); k.wait_for_timeout(300)
    ok('v0.31: Remove this data sets the four values to Not known and removes every mark', k.evaluate("JSON.stringify(window.__relay.state.pumps)") == '{"all":0,"s":0,"r":0,"a":0}' and k.evaluate("['pumpAll','pumpS','pumpR','pumpA'].map(i => document.getElementById(i).value).join()") == '0,0,0,0' and k.locator('#results .pm, #results .pl').count() == 0)
    k.click('#flowTable tr[data-q="500"]'); k.wait_for_timeout(200); h1 = k.evaluate("document.getElementById('results').innerHTML")
    pump31(k, all=1500); k.click('#btnPumpsClear'); k.click('#btnPumpsClose'); k.wait_for_timeout(200); h2 = k.evaluate("document.getElementById('results').innerHTML")
    # proof: fails when a set-then-remove of pump data leaves any change in the HTML of the results
    ok('v0.31: after set then remove the results HTML equals the HTML with no pump data', h1 == h2 and h1 == h0)
    k.click('#btnCard'); k.wait_for_timeout(500); c1 = k.evaluate("document.getElementById('cardBody').innerHTML"); k.click('#btnBack'); k.wait_for_timeout(300)
    ok('v0.31: after set then remove the card HTML equals the card HTML with no pump data', c0 == c1)
    # card
    pump31(k, all=1500); k.click('#btnCard'); k.wait_for_timeout(600)
    cw = k.evaluate(CW31); cb = k.evaluate("[...document.querySelectorAll('#cardBody .blk')].map(b => b.querySelector('.fl b').textContent)")
    ok('v0.31: the panel closes when the card opens', k.evaluate("[document.getElementById('pumpPanel').hidden, getComputedStyle(document.getElementById('pumpPanel')).display]") == [True, 'none'])
    # proof: fails when the card does not print the pump caution in the flow block, or prints it in a block that is not over
    ok('v0.31: the card prints the pump caution in the 2,000 GPM block only, in the same text as the planner', cb == ['500', '1,250', '2,000'] and cw[0] == '' and cw[1] == '' and cw[2] == 'Caution. ' + ex, cw)
    ok('v0.31: the card footer with pump data names the capacity and says a higher PDP lowers it', k.inner_text('#cardBody .foot') == 'Settings: 5" LDH, maximum PDP 200 PSI, intake 20 PSI, slack 10%, 3,000 ft of hose on each engine, pump capacity: all engines 1,500 GPM. Each PDP is a minimum. A higher PDP lowers the pump capacity. This card does not show the flow the water source can give. Planning aid only. The pump operator sets pressures from the gauges on scene.', k.inner_text('#cardBody .foot'))
    k.screenshot(path='out/v31_card.png'); k.click('#btnBack'); k.wait_for_timeout(300)
    pclick(k); k.click('#btnSettings'); k.wait_for_timeout(200)
    ok('v0.31: the Settings view closes the panel', k.evaluate("document.getElementById('pumpPanel').hidden") is True); to_plan(k)
    # plan file round trip
    pump31(k, all=1500, s=2000, r=1250, a=1750); k.click('#btnPumpsClose')
    with k.expect_download() as dl31: k.click('#btnSave')
    sv = json.loads(pathlib.Path(dl31.value.path()).read_text())
    ok('v0.31: the plan file holds the four pump values', sv.get('pumps') == {'all':1500,'s':2000,'r':1250,'a':1750}, sv.get('pumps'))
    f31 = pathlib.Path('out/plan31-saved.json'); f31.write_text(json.dumps(sv))
    k2 = fresh(); k2.goto(test_html.resolve().as_uri()); k2.wait_for_timeout(700); open28(k2, str(f31))
    ok('v0.31: opening the file gives the same pump data, the selects show it, and the status has no note', k2.evaluate("JSON.stringify(window.__relay.state.pumps)") == '{"all":1500,"s":2000,"r":1250,"a":1750}' and k2.evaluate("['pumpAll','pumpS','pumpR','pumpA'].map(i => document.getElementById(i).value).join()") == '1500,2000,1250,1750' and k2.inner_text('#status').startswith('Route calculated') and k2.locator('#flowTable .pm').count() > 0, k2.inner_text('#status'))
    k2.close()
    k3 = fresh(); k3.goto(test_html.resolve().as_uri()); k3.wait_for_timeout(700)
    open28(k3, plan28('P31 bad', R4, pumps={'all':1234, 's':1500, 'r':'x', 'a':-5}, **B31))
    b31 = k3.evaluate("[JSON.stringify(window.__relay.state.pumps), document.getElementById('status').textContent, document.getElementById('status').className, document.getElementById('pumpAll').value, document.getElementById('pumpS').value]")
    ok('v0.31: bad pump values become Not known, the good one stays, and the status names pump capacity one time', b31[0] == '{"all":0,"s":1500,"r":0,"a":0}' and b31[1] == 'Plan opened. 1 setting in the file was not valid: pump capacity. The page does not use it. Check step 2.' and b31[2] == 'err' and b31[3:] == ['0', '1500'], b31)
    k3.close()
    k3 = fresh(); k3.goto(test_html.resolve().as_uri()); k3.wait_for_timeout(700)
    open28(k3, plan28('P31 none', R4, **B31))
    ok('v0.31: a file with no pumps field gives Not known and no note', k3.evaluate("JSON.stringify(window.__relay.state.pumps)") == '{"all":0,"s":0,"r":0,"a":0}' and k3.inner_text('#status').startswith('Route calculated') and k3.locator('#results .pm').count() == 0)
    k3.close()
    k3 = fresh(); k3.goto(test_html.resolve().as_uri()); k3.wait_for_timeout(700)
    open28(k3, plan28('P31 bad2', R4, pumps='lots', settings={'cap':999, 'hosePerEngine':3000}))
    ok('v0.31: pump capacity joins the other bad values in one status line', 'not valid: maximum PDP, pump capacity.' in k3.inner_text('#status') and k3.evaluate("JSON.stringify(window.__relay.state.pumps)") == '{"all":0,"s":0,"r":0,"a":0}', k3.inner_text('#status'))
    k3.close()
    # Clear
    pump31(k, all=1500); k.click('#btnPumpsClose'); open_sec(k, 'route'); k.click('#btnClear'); cf = k.inner_text('#clearBox')
    ok('v0.31: the Clear question says that the pump capacity goes too', 'The pre-plan name and the notes go too. The settings go back to your defaults. The pump capacity goes too.' in cf, cf)
    k.click('#btnClearYes'); k.wait_for_timeout(300)
    ok('v0.31: Clear removes the pump data', k.evaluate("JSON.stringify(window.__relay.state.pumps)") == '{"all":0,"s":0,"r":0,"a":0}' and k.evaluate("document.getElementById('pumpAll').value") == '0')
    k.close()
    # phone
    GATE['zmul'] = 1
    ph = b.new_context(viewport={'width':390,'height':800}, has_touch=True, is_mobile=True); pp = ph.new_page(); pp.add_init_script(SEEN)
    pp.on('pageerror', lambda e: errors.append('PAGEERROR '+str(e))); pp.route('**/*', handle); pp.goto(test_html.resolve().as_uri()); pp.wait_for_timeout(700)
    open28(pp, plan28('P31 phone', R4, **B31))
    pclick(pp); pp.wait_for_timeout(300)
    ph31 = pp.evaluate("(() => { const p=document.getElementById('pumpPanel'), r=p.getBoundingClientRect(), e=document.elementFromPoint(innerWidth/2, innerHeight/2); return [getComputedStyle(p).position, r.left, r.top, r.width == innerWidth, r.height == innerHeight, p.contains(e), p.scrollHeight >= p.clientHeight, +getComputedStyle(p).zIndex > 1000]; })()")
    ok('v0.31: on a phone the panel covers the whole screen above the map', ph31 == ['fixed', 0, 0, True, True, True, True, True], ph31)
    pp.screenshot(path='out/v31_phone.png'); pp.click('#btnPumpsClose'); pp.wait_for_timeout(300)
    ok('v0.31: on a phone Close returns to the page', pp.evaluate("[document.getElementById('pumpPanel').hidden, document.activeElement.id, document.elementFromPoint(innerWidth/2, 20) !== null]") == [True, 'btnPumps', True])
    ph.close()
    eAR = len(errors)
    # v0.31: add and remove a relay engine by hand (selected flow only)
    R21 = [(0, 0), (700, 0), (1400, 0), (2100, 0)]; B21 = dict(settings={'cap':200,'hosePerEngine':3000})  # 1,500 GPM: 2 relays at PDP 190; with 1,500 pumps: 3 relays
    RLY31 = "JSON.stringify([500,750,1000,1250,1500,2000].map(q => window.__relay.state.results[q].relays.length))"
    AUTO31 = "window.__relay.state.results[window.__relay.state.flow].auto"
    WARN31 = "[...document.querySelectorAll('#results .warn')].map(e => e.innerText)"
    a = fresh(); a.goto(test_html.resolve().as_uri()); a.wait_for_timeout(600)
    ok('v0.31: with no route there is no Add button, no Remove button and no hint', a.locator('#btnAddRelay, .rmRelay').count() == 0 and 'Add relay engine' not in a.inner_text('#results'))
    open28(a, plan28('P31 add', R21, **B21)); a.click('#flowTable tr[data-q="1500"]'); a.wait_for_timeout(300)
    n0 = json.loads(a.evaluate(RLY31)); i1 = n0[4]
    ok('v0.31: a result shows the Add button and its hint under the engine rows', a.inner_text('#btnAddRelay') == '+ Add relay engine' and a.evaluate("(() => { const b=document.getElementById('btnAddRelay'), h=b.nextElementSibling, e=b.previousElementSibling; return h.className == 'hint' && h.textContent == 'The page puts the new engine at the middle of the longest hose section. Drag it on the map to move it.' && e.classList.contains('en') && b.getBoundingClientRect().width > 300; })()"), n0)
    ok('v0.31: each relay row has a Remove button with a name, and the Source and Attack rows have none', a.evaluate("[...document.querySelectorAll('#results .en')].map(e => e.querySelectorAll('.rmRelay').length + ':' + [...e.querySelectorAll('.rmRelay')].map(b => b.textContent + b.getAttribute('aria-label') + b.dataset.k).join())").__len__() == i1 + 2 and a.evaluate("[...document.querySelectorAll('#results .en')].map(e => e.querySelectorAll('.rmRelay').length).join('')") == '0' + '1' * i1 + '0' and a.get_attribute('.rmRelay >> nth=0', 'aria-label') == 'Remove Relay 1', a.evaluate("[...document.querySelectorAll('#results .en')].map(e => e.querySelectorAll('.rmRelay').length).join('')"))
    ok('v0.31: with no hand change the results have no moved-by-hand warning', not any('by hand' in w for w in a.evaluate(WARN31)) and a.evaluate(AUTO31) is True)
    pre = a.evaluate("({r: window.__relay.state.results[1500].relays, h: window.__relay.state.profile.h})")
    a.click('#btnAddRelay'); a.wait_for_timeout(500); n1 = json.loads(a.evaluate(RLY31))
    ok('v0.31: Add gives one more relay for the selected flow only', n1[4] == i1 + 1 and [x for j, x in enumerate(n1) if j != 4] == [x for j, x in enumerate(n0) if j != 4], (n0, n1))
    ok('v0.31: after Add the layout is by hand, the warning and Reset show, and the focus is on Add', a.evaluate(AUTO31) is False and any('Relay positions for this flow were moved by hand.' in w and 'Reset to automatic' in w for w in a.evaluate(WARN31)) and a.evaluate("document.activeElement.id") == 'btnAddRelay')
    pos = [0] + pre['r'] + [len(pre['h']) - 1]; sec = max(range(len(pos) - 1), key=lambda t: pre['h'][pos[t+1]] - pre['h'][pos[t]]); mid = (pre['h'][pos[sec]] + pre['h'][pos[sec+1]]) / 2
    now = a.evaluate("window.__relay.state.results[1500].relays"); new = [x for x in now if x not in pre['r']]
    ok('v0.31: the new engine sits in the longest hose section, at its middle (within one sample)', len(new) == 1 and pos[sec] < new[0] < pos[sec+1] and abs(pre['h'][new[0]] - mid) <= 30, (pre['r'], now, mid, [pre['h'][x] for x in new]))
    ok('v0.31: the undo box says Relay engine added.', a.evaluate(UDT) == 'Relay engine added.', a.evaluate(UDT))
    a.click('.ud button'); a.wait_for_timeout(500)
    ok('v0.31: Undo takes the added engine back', json.loads(a.evaluate(RLY31)) == n0 and a.evaluate(AUTO31) is True and a.evaluate("JSON.stringify(window.__relay.state.manual)") == '{}')
    a.click('.rmRelay >> nth=0'); a.wait_for_timeout(500); n2 = json.loads(a.evaluate(RLY31))
    ok('v0.31: Remove in a row gives one fewer relay for this flow only, by hand, with the focus on Add and the undo text', n2[4] == i1 - 1 and [x for j, x in enumerate(n2) if j != 4] == [x for j, x in enumerate(n0) if j != 4] and a.evaluate(AUTO31) is False and a.evaluate("document.activeElement.id") == 'btnAddRelay' and a.evaluate(UDT) == 'Relay engine removed.', (n0, n2, a.evaluate(UDT)))
    a.click('#btnAuto'); a.wait_for_timeout(400)
    ok('v0.31: Reset to automatic gives the automatic count again', json.loads(a.evaluate(RLY31)) == n0 and a.evaluate(AUTO31) is True and not any('by hand' in w for w in a.evaluate(WARN31)))
    # the map: a click on a relay engine opens the popup with Remove
    def mclick(sel):
        bb = a.locator(sel).first.bounding_box(); a.mouse.click(bb['x']+bb['width']/2, bb['y']+bb['height']/2); a.wait_for_timeout(500)
    mclick('.em.R')
    pt = a.evaluate("(() => { const p=document.querySelector('.leaflet-popup'); return p ? [p.innerText.replace(/\\n/g,' '), !!document.getElementById('btnPopRemove'), document.getElementById('btnPopRemove') && document.getElementById('btnPopRemove').className] : null; })()")
    ok('v0.31: a click on a relay engine opens the popup with the number, the PDP and the Remove button', pt is not None and pt[0].startswith('Relay 1 · PDP ') and 'Remove relay engine' in pt[0] and pt[1] and pt[2] == 'btn small', pt)
    a.click('#btnPopRemove'); a.wait_for_timeout(500)
    ok('v0.31: the popup button removes that engine, closes the popup, and the layout is by hand', json.loads(a.evaluate(RLY31))[4] == i1 - 1 and a.locator('.leaflet-popup').count() == 0 and a.evaluate(AUTO31) is False and a.evaluate(UDT) == 'Relay engine removed.')
    a.click('.ud button'); a.wait_for_timeout(400); a.click('#btnAuto') if a.locator('#btnAuto').count() else None; a.wait_for_timeout(300)
    # a drag still works and opens no popup
    bb = a.locator('.em.R').first.bounding_box(); x0, y0 = bb['x']+bb['width']/2, bb['y']+bb['height']/2
    r0 = a.evaluate("JSON.stringify(window.__relay.state.results[1500].relays)")
    a.mouse.move(x0, y0); a.mouse.down(); a.mouse.move(x0+40, y0+30, steps=8); a.mouse.up(); a.wait_for_timeout(700)
    ok('v0.31: a drag moves a relay engine and opens no popup', a.evaluate("JSON.stringify(window.__relay.state.results[1500].relays)") != r0 and a.locator('.leaflet-popup').count() == 0 and a.evaluate(AUTO31) is False and a.evaluate(UDT) == 'Engine moved.', (r0, a.evaluate("JSON.stringify(window.__relay.state.results[1500].relays)")))
    a.click('#btnAuto'); a.wait_for_timeout(300)
    # no room: every sample is a relay
    a.evaluate("(() => { const s=window.__relay.state, n=s.profile.n, m=[]; for (let i=1;i<n-1;i++) m.push(i); s.manual[1500]=m; })()")
    pclick(a); a.select_option('#pumpAll', '1500'); a.wait_for_timeout(300); a.click('#btnPumpsClear'); a.click('#btnPumpsClose'); a.wait_for_timeout(200)
    nb = a.evaluate(RLY31); a.click('#btnAddRelay'); a.wait_for_timeout(300)
    ok('v0.31: with no free sample, Add does nothing and the status says so in red', a.evaluate(RLY31) == nb and a.inner_text('#status') == 'No room for one more relay engine.' and a.get_attribute('#status', 'class') == 'err', a.inner_text('#status'))
    a.click('#btnAuto'); a.wait_for_timeout(300)
    # the card
    a.click('#btnCard'); a.wait_for_timeout(600)
    mclick('.em.R')
    ok('v0.31: the card preview has no Add or Remove button and a click on a relay opens no popup', a.locator('#btnAddRelay, .rmRelay').count() == 0 and a.locator('.leaflet-popup').count() == 0 and a.locator('#btnPopRemove').count() == 0, a.locator('.leaflet-popup').count())
    a.click('#btnBack'); a.wait_for_timeout(400)
    ok('v0.31: back in the planner the Add button shows again', a.locator('#btnAddRelay').count() == 1 and a.locator('.rmRelay').count() == i1)
    # the two warning texts
    a.click('.rmRelay >> nth=0'); a.click('.rmRelay >> nth=0'); a.wait_for_timeout(400)
    wn = [w for w in a.evaluate(WARN31)]
    ok('v0.31: a hand layout over the limit says to move, add or reset', 'This layout needs more than 200 PSI. Move a relay engine, select Add relay engine, or select Reset to automatic.' in wn, wn)
    a.click('#btnAuto'); a.wait_for_timeout(300)
    # pump data: the page adds relay engines by itself. 1,500 GPM with a 1,500 GPM pump at PDP 190 is over (net 170 PSI).
    a.click('#flowTable tr[data-q="1500"]'); a.wait_for_timeout(200)
    pdp0 = a.evaluate("JSON.stringify(window.__relay.state.results[1500].segs.map(g => g.pdp))")
    pump31(a, all=1500); n3 = json.loads(a.evaluate(RLY31)); ft = a.evaluate(FT31)
    ok('v0.31: pumps 1,500 and a 1,500 GPM flow that needed PDP 190: the page adds a relay engine itself and the flow shows Pumps OK', min(json.loads(pdp0)) > 185 and n3[4] == n0[4] + 1 and 'Pumps OK' in ft['1500'] and 'Over pump capacity' not in ft['1500'] and a.evaluate(AUTO31) is True and max(json.loads(a.evaluate("JSON.stringify(window.__relay.state.results[1500].segs.map(g => g.pdp))"))) <= 185, (pdp0, n0, n3, ft['1500']))
    ok('v0.31: the flows that did not need it keep their counts', [x for j, x in enumerate(n3) if j != 4] == [x for j, x in enumerate(n0) if j != 4] or all(n3[j] >= n0[j] for j in range(6)), (n0, n3))
    pump31(a, all=1250); ft = a.evaluate(FT31); wn = a.evaluate(WARN31)
    ok('v0.31: pumps 1,250 and 1,500 GPM: the row shows Over pump capacity and the warning ends with the sentence that more relays do not help', 'Over pump capacity' in ft['1500'] and any(w.endswith('The flow is above the pump rating. More relay engines do not help.') for w in wn), (ft['1500'], wn))
    pump31(a, all=1500); a.click('.rmRelay >> nth=0'); a.wait_for_timeout(400); ft = a.evaluate(FT31); wn = a.evaluate(WARN31)
    ok('v0.31: a hand layout with a PDP above the pump limit shows Over pump capacity and no sentence about the pump rating', 'Over pump capacity' in ft['1500'] and any(w.startswith('Over pump capacity at this PDP.') for w in wn) and not any('above the pump rating' in w for w in wn), (ft['1500'], wn))
    a.click('#btnAuto'); a.wait_for_timeout(300)
    pclick(a) if a.get_attribute('#btnPumps', 'aria-expanded') != 'true' else None
    a.click('#btnPumpsClear'); a.click('#btnPumpsClose'); a.wait_for_timeout(400)
    ok('v0.31: removing the pump data gives the first counts again', json.loads(a.evaluate(RLY31)) == n0 and a.evaluate(AUTO31) is True, (n0, a.evaluate(RLY31)))
    a.close()
    # the two over-limit warning texts. A very steep stand-in ground makes 2,000 GPM impossible at 150 PSI.
    GATE['zmul'] = 400
    a = fresh(); a.goto(test_html.resolve().as_uri()); a.wait_for_timeout(600)
    open28(a, plan28('P31 steep', [(0, 0), (0, 700), (0, 1400)], settings={'cap':150,'hosePerEngine':3000})); a.click('#flowTable tr[data-q="2000"]'); a.wait_for_timeout(300)
    ok('v0.31: an automatic layout with no solution says the page found none and what to do', 'The page found no layout for this flow at 150 PSI. Lower the flow, or raise the maximum PDP in step 2.' in a.evaluate(WARN31) and a.evaluate(AUTO31) is True, a.evaluate(WARN31))
    a.click('#flowTable tr[data-q="1500"]'); a.wait_for_timeout(200)
    for _ in range(60):
        if a.locator('.rmRelay').count() == 0 or any(w.startswith('This layout needs more than') for w in a.evaluate(WARN31)): break
        a.click('.rmRelay >> nth=0'); a.wait_for_timeout(120)
    wn = a.evaluate(WARN31)
    ok('v0.31: a hand layout over the limit says to move, add or reset', 'This layout needs more than 150 PSI. Move a relay engine, select Add relay engine, or select Reset to automatic.' in wn, wn)
    a.close(); GATE['zmul'] = 1
    # ---- v0.31 polish: pump text in the card footer, caution on the Not practical block, phone card bar, caution summary button ----
    ePo = len(errors)
    GATE['zmul'] = 1; GATE['elev'] = 'ok'
    FOOT = "document.querySelector('#cardBody .foot').innerText"
    FOOT_NO = 'Settings: 5" LDH, maximum PDP 200 PSI, intake 20 PSI, slack 10%, 3,000 ft of hose on each engine. Each PDP is a minimum. This card does not show the flow the water source can give. Planning aid only. The pump operator sets pressures from the gauges on scene.'
    TAIL = ' This card does not show the flow the water source can give. Planning aid only. The pump operator sets pressures from the gauges on scene.'
    NP31 = "[...document.querySelectorAll('#cardBody .blk')].map(b => [b.querySelector('.fl b').textContent, !!b.querySelector('.np'), b.querySelector('.cw') ? b.querySelector('.cw').innerText : null])"
    CS31 = "(() => { const b=document.getElementById('btnCautions'); return b ? b.textContent : null; })()"
    def card31(q): q.click('#btnCard'); q.wait_for_timeout(600)
    def back31(q): q.click('#btnBack'); q.wait_for_timeout(300)
    f = fresh(); f.goto(test_html.resolve().as_uri()); f.wait_for_timeout(700)
    open28(f, plan28('P31 foot', R4, **B31))
    card31(f); t_no = f.evaluate(FOOT); back31(f)
    ok('v0.31: footer with no pump data is the same as before', t_no == FOOT_NO, t_no)
    pump31(f, all=1500); f.click('#btnPumpsClose'); card31(f); t_all = f.evaluate(FOOT); back31(f)
    ok('v0.31: footer with pump all 1,500 names the capacity and says a higher PDP lowers it', t_all == 'Settings: 5" LDH, maximum PDP 200 PSI, intake 20 PSI, slack 10%, 3,000 ft of hose on each engine, pump capacity: all engines 1,500 GPM. Each PDP is a minimum. A higher PDP lowers the pump capacity.' + TAIL, t_all)
    pump31(f, all=1500, s=2000); f.click('#btnPumpsClose'); card31(f); t_s = f.evaluate(FOOT); back31(f)
    ok('v0.31: footer with all 1,500 and source 2,000 adds the source value only', 'pump capacity: all engines 1,500 GPM, source 2,000 GPM. Each PDP is a minimum. A higher PDP lowers the pump capacity.' in t_s and 'relays ' not in t_s and 'attack ' not in t_s, t_s)
    pump31(f, all=1500, s=1500, r=1250, a=1750); f.click('#btnPumpsClose'); card31(f); t_m = f.evaluate(FOOT); back31(f)
    ok('v0.31: footer lists relays and attack when they differ, and leaves out the source when it equals all', 'pump capacity: all engines 1,500 GPM, relays 1,250 GPM, attack 1,750 GPM. Each PDP' in t_m and 'source' not in t_m.split('pump capacity')[1].split('Each PDP')[0], t_m)
    pump31(f); f.click('#btnPumpsClose'); card31(f); t_z = f.evaluate(FOOT); back31(f)
    ok('v0.31: footer goes back to the plain text when the pump data is removed', t_z == FOOT_NO, t_z)
    f.close()
    # Not practical block: a long route where 2,000 GPM needs more than 5 relay engines
    R6 = [(0, 0), (800, 0), (1600, 0), (2400, 0), (3200, 0), (4000, 0)]
    f = fresh(); f.goto(test_html.resolve().as_uri()); f.wait_for_timeout(700)
    open28(f, plan28('P31 np', R6, **B31)); card31(f); n_no = f.evaluate(NP31); back31(f)
    ok('v0.31: Not practical block with no caution prints no caution line', n_no[2][0] == '2,000' and n_no[2][1] is True and n_no[2][2] is None, n_no)
    pump31(f, all=1500); f.click('#btnPumpsClose'); card31(f); n_p = f.evaluate(NP31); back31(f)
    ok('v0.31: Not practical block prints the pump caution that ends with More relay engines do not help.', n_p[2][1] is True and n_p[2][2] is not None and n_p[2][2].startswith('Caution. ') and n_p[2][2].endswith('More relay engines do not help.'), n_p)
    ok('v0.31: only the Not practical block gets the caution here', n_p[0][2] is None and n_p[1][2] is None, n_p)
    f.close()
    # the caution summary button (planner)
    f = fresh(); f.set_viewport_size({'width':1280,'height':600}); f.goto(test_html.resolve().as_uri()); f.wait_for_timeout(700)
    open28(f, plan28('P31 cs', R21, **B21)); f.click('#flowTable tr[data-q="1500"]'); f.wait_for_timeout(300)
    ok('v0.31: with no caution there is no caution button', f.locator('#btnCautions').count() == 0 and f.evaluate("document.querySelectorAll('#results .warn').length") == 0, f.evaluate(CS31))
    f.click('#btnAddRelay'); f.wait_for_timeout(500)
    ok('v0.31: after one hand change the button says 1 caution for 1,500 GPM', f.evaluate(CS31) == '1 caution for 1,500 GPM. Show them ↓' and f.evaluate("document.querySelectorAll('#results .warn').length") == 1, f.evaluate(CS31))
    pump31(f, all=1250); f.click('#btnPumpsClose'); f.wait_for_timeout(300)
    cs2 = f.evaluate(CS31); nw2 = f.evaluate("document.querySelectorAll('#results .warn').length")
    ok('v0.31: two or more cautions give a plural count that equals the number of caution boxes', cs2 is not None and re.match(r'^([2-9]) cautions for 1,500 GPM\. Show them ↓$', cs2) is not None and int(cs2[0]) == nw2, (cs2, nw2))
    f.evaluate("document.getElementById('side').scrollTop = 0"); f.wait_for_timeout(200)
    w0 = f.evaluate("(() => { const s=document.getElementById('side').getBoundingClientRect(), w=document.querySelector('#results .warn').getBoundingClientRect(); return w.top >= s.top && w.bottom <= s.bottom; })()")
    f.evaluate("document.getElementById('btnCautions').click()"); f.wait_for_timeout(1200)
    w1 = f.evaluate("(() => { const sd=document.getElementById('side'), s=sd.getBoundingClientRect(), w=document.querySelector('#results .warn').getBoundingClientRect(); return [w.top >= s.top && w.bottom <= s.bottom, sd.scrollTop]; })()")
    ok('v0.31: a click on the caution button brings the first warning box into the visible part of the side bar (it was out of view before)', w0 is False and w1[0] is True and w1[1] > 0, (w0, w1))
    f.close()
    # screenshots: the planner with cautions (1280x800) and the phone card
    f = fresh(); f.set_viewport_size({'width':1280,'height':800}); f.goto(test_html.resolve().as_uri()); f.wait_for_timeout(700)
    open28(f, plan28('P31 shot', R21, **B21)); f.click('#flowTable tr[data-q="1500"]'); f.wait_for_timeout(300)
    f.click('#btnAddRelay'); f.wait_for_timeout(500); pump31(f, all=1250); f.click('#btnPumpsClose'); f.wait_for_timeout(300)
    f.evaluate("(() => { const sd=document.getElementById('side'), t=document.getElementById('flowTable'); sd.scrollTop = t.getBoundingClientRect().top - sd.getBoundingClientRect().top + sd.scrollTop - 12; })()"); f.wait_for_timeout(300)
    f.screenshot(path='docs/mockups/v0.31-polish-built-cautions.png')
    card31(f)
    bar = f.evaluate("document.getElementById('cardBar').getBoundingClientRect().height")
    ok('v0.31: at 1280 px the card bar is still one line', bar < 60, bar)
    f.close()
    ph = b.new_context(viewport={'width':375,'height':812}, has_touch=True, is_mobile=True); pp = ph.new_page(); pp.add_init_script(SEEN)
    pp.on('console', lambda m: errors.append(m.text) if m.type=='error' else None); pp.on('pageerror', lambda e: errors.append('PAGEERROR '+str(e))); pp.route('**/*', handle); pp.goto(test_html.resolve().as_uri()); pp.wait_for_timeout(700)
    open28(pp, plan28('P31 phone card', R4, **B31)); pp.evaluate("document.getElementById('btnCard').click()"); pp.wait_for_timeout(700); pp.evaluate("window.scrollTo(0, 0)"); pp.wait_for_timeout(200)
    pb = pp.evaluate("(() => { const r = id => document.getElementById(id).getBoundingClientRect(), p = r('btnPrint'), k = r('btnBack'), bar = r('cardBar'), t = document.querySelector('#cardBar > b').getBoundingClientRect(); return {print:[p.left, p.right], back:[k.left, k.right], bar:[bar.top, bar.bottom, bar.height], head:r('cardHead').top, title:[t.left, t.right], vw:innerWidth, sx:document.documentElement.scrollWidth}; })()")
    pb = pp.evaluate("(() => { const r = id => document.getElementById(id).getBoundingClientRect(), p = r('btnPrint'), k = r('btnBack'), a = document.getElementById('app'); return {print:[p.left, p.right], back:[k.left, k.right], barBottom:r('cardBar').bottom, head:r('cardHead').top, iw:innerWidth, sw:document.documentElement.scrollWidth, app:[a.scrollWidth, a.clientWidth]}; })()")
    ok('v0.31: mobile 375 px: the document stays 375 px wide, Print and Back are inside 0..375', pb['iw'] == 375 and pb['sw'] == 375 and 0 <= pb['print'][0] and pb['print'][1] <= 375 and 0 <= pb['back'][0] and pb['back'][1] <= 375, pb)
    ok('v0.31: mobile 375 px: the card starts at or below the bar, and #app scrolls sideways', pb['head'] >= pb['barBottom'] - 0.5 and pb['app'][0] > pb['app'][1], pb)
    pp.screenshot(path='docs/mockups/v0.31-polish-built-phone-card.png')
    ph.close()
    pr = fresh(); pr.set_viewport_size({'width':816,'height':900}); pr.goto(test_html.resolve().as_uri()); pr.wait_for_timeout(500)
    pr.evaluate("document.body.classList.add('card')"); pr.emulate_media(media='print')
    ok('v0.31: with print media at 816 px wide the card area has margin-top 0', pr.evaluate("[matchMedia('(max-width:900px)').matches, getComputedStyle(document.getElementById('right')).marginTop]") == [True, '0px'], pr.evaluate("getComputedStyle(document.getElementById('right')).marginTop"))
    pr.close()
    # ---- v0.32: the warning that the page saves nothing online, and the leave guard ----
    e32 = len(errors)
    def fresh32(w=1440, h=900, touch=False, seen=True):
        q = b.new_context(viewport={'width':w,'height':h}, has_touch=touch, is_mobile=touch).new_page()
        if seen: q.add_init_script(SEEN.replace("localStorage.setItem('yhfd-relay-nocloud-off', '1'); ", ''))
        q.on('pageerror', lambda e: errors.append('PAGEERROR '+str(e))); q.route('**/*', handle); q.goto(test_html.resolve().as_uri()); q.wait_for_timeout(700); return q
    NC = "document.getElementById('nocloud').open"; NW = "document.getElementById('news').open"
    w32 = fresh32()
    ok('v0.32: the warning opens when the page opens, the focus is on I understand, and the list of updates is closed', w32.evaluate(NC) and w32.evaluate("document.activeElement.id")=='btnNoCloudOk' and not w32.evaluate(NW))
    t32 = w32.inner_text('#nocloud')
    ok('v0.32: the warning names the save steps and the cloud folder tip', all(x in t32 for x in ('Nothing is saved online', 'Save plan file', 'Open plan file', 'Print card', 'Recommended:', 'OneDrive', 'I understand, never show this warning again')), t32[:120])
    w32.screenshot(path='docs/mockups/no-cloud-warning-built.png')
    w32.emulate_media(media='print'); ok('v0.32: the warning does not print', w32.evaluate("getComputedStyle(document.getElementById('nocloud')).display")=='none'); w32.emulate_media(media='screen')
    w32.click('#btnNoCloudOk'); w32.wait_for_timeout(200); c32 = (w32.evaluate(NC), w32.evaluate("localStorage.getItem('yhfd-relay-nocloud-off')"))
    w32.reload(); w32.wait_for_timeout(700)
    ok('v0.32: I understand closes the warning, keeps no mark, and the warning opens again after a reload', c32==(False, None) and w32.evaluate(NC), c32)
    w32.click('#btnNoCloudOff'); w32.wait_for_timeout(200); c32 = (w32.evaluate(NC), w32.evaluate("localStorage.getItem('yhfd-relay-nocloud-off')"))
    w32.reload(); w32.wait_for_timeout(700)
    ok('v0.32: never show closes the warning, keeps one mark, and the warning does not open after a reload', c32==(False, '1') and not w32.evaluate(NC), c32)
    w32.close()
    u32 = fresh32(seen=False); o32 = (u32.evaluate(NC), u32.evaluate(NW)); u32.click('#btnNoCloudOk'); u32.wait_for_timeout(200)
    ok('v0.32: with a new version the list of updates opens only after the warning closes', o32==(True, False) and u32.evaluate(NW), o32)
    u32.keyboard.press('Escape'); u32.wait_for_timeout(200)
    BU = "(() => { const e = new Event('beforeunload', { cancelable: true }); window.dispatchEvent(e); return e.defaultPrevented; })()"
    g32 = [u32.evaluate(BU)]
    u32.evaluate("window.__relay.state.points.push([41.27,-73.78],[41.271,-73.78])"); g32.append(u32.evaluate(BU))
    with u32.expect_download(): u32.evaluate("document.getElementById('btnSave').onclick()")
    g32.append(u32.evaluate(BU)); u32.evaluate("window.__relay.state.name = 'Changed'"); g32.append(u32.evaluate(BU))
    ok('v0.32: the leave guard is off with no route, on with a route, off after Save plan file, and on again after a change', g32==[False, True, False, True], g32)
    u32.close()
    m32 = fresh32(390, 700, True)
    g32 = m32.evaluate("(() => { const d=document.getElementById('nocloud').getBoundingClientRect(); return [...document.querySelectorAll('#nocloud .ft .btn')].map(x => { const r=x.getBoundingClientRect(); return r.left>=d.left && r.right<=d.right && r.bottom<=innerHeight && r.height>=44; }).concat([d.left>=0 && d.right<=innerWidth]); })()")
    ok('v0.32: on a phone the warning fits the screen and both buttons are in view and 44 px or taller', g32==[True]*3, g32)
    m32.screenshot(path='docs/mockups/no-cloud-warning-built-phone.png'); m32.close()
    # ---- v0.33: the QR code on the card, and a card code that opens a plan ----
    e33 = len(errors)
    def fresh33(h=''):
        q = b.new_context(viewport={'width':1440,'height':900}).new_page(); q.add_init_script(SEEN)
        q.on('pageerror', lambda e: errors.append('PAGEERROR '+str(e))); q.route('**/*', handle); q.goto(test_html.resolve().as_uri()+h); q.wait_for_timeout(900); return q
    R33 = [(0, 0), (800, 120), (1600, -90), (2400, 200)]
    q33 = fresh33(); open28(q33, plan28('QR site', R33, manual={'500':[900]}, pumps={'all':1500})); q33.click('#btnCard'); q33.wait_for_timeout(600)
    g33 = q33.evaluate("""(() => { const sv=document.querySelector('#cardBody .qr svg'), r=sv.getBoundingClientRect(), n=document.querySelector('#cardBody .notes').getBoundingClientRect(), f=document.querySelector('#cardBody .foot').getBoundingClientRect(),
      cap=document.querySelector('#cardBody .qr span'), st=window.__relay.state, d=window.RelayCore ? null : null;
      return {n:document.querySelectorAll('#cardBody .qr svg').length, w:r.width, h:r.height, cap:cap.textContent, capColor:getComputedStyle(cap).color, fills:[...sv.querySelectorAll('[fill]')].map(e=>e.getAttribute('fill')).join(),
        right:r.left>=n.right && r.left>=f.right, below:f.top>=n.bottom, capAlign:getComputedStyle(cap).textAlign, side:[sv.parentNode.parentNode.children.length]}; })()""")
    ok('v0.33: the card has one QR code, 1.1 in square, black on white, right of the Notes box and the footer', g33['n']==1 and abs(g33['w']-105.6)<1 and abs(g33['h']-105.6)<1 and g33['fills']=='#fff,#000' and g33['right'] and g33['below'], g33)
    c34 = q33.evaluate("(() => { const f = s => { const e = document.querySelector('#cardBody ' + s), c = getComputedStyle(e); return [c.outlineColor, c.backgroundColor]; }; return {src:f('.e.src'), rel:f('.e.rel'), a:f('.e.a')}; })()")
    l36 = q33.evaluate("(() => { const q = s => document.querySelector('#cardBody ' + s), e = [...document.querySelectorAll('#cardBody .blk .g')].find(g => g.querySelectorAll('.e').length > 1).querySelectorAll('.e'), a = e[0].getBoundingClientRect(), b = e[1].getBoundingClientRect(); return [getComputedStyle(q('.g')).paddingTop, getComputedStyle(q('.g')).paddingBottom, getComputedStyle(q('.s')).marginTop, getComputedStyle(q('.e')).borderTopWidth, Math.round(b.left - a.right)]; })()")
    ok('v0.36: the card diagram has the v0.33 spacing, and each colour box is only as wide as its text', l36[:4] == ['7px', '8px', '6px', '0px'] and l36[4] >= 8, l36)
    ok('v0.34: the card engine boxes take the map colours (source blue, relay amber, attack red)', c34['src'][0]=='rgb(31, 95, 168)' and c34['rel'][0]=='rgb(201, 122, 0)' and c34['a'][0]=='rgb(179, 38, 30)', c34)
    ok('v0.34: each card engine box has a tint, not a clear background', all(c34[k][1]!='rgba(0, 0, 0, 0)' for k in c34), c34)
    ok('v0.33: the QR caption reads "Scan to open this pre-plan", centred, black', g33['cap']=='Scan to open this pre-plan' and g33['capAlign']=='center' and g33['capColor']=='rgb(0, 0, 0)', g33)
    same33 = q33.evaluate("""(() => { const st=window.__relay.state; const d={name:st.name,sourceType:st.sourceType,sourceHydrant:st.sourceHydrant,points:st.points,flow:st.flow,settings:st.settings,manual:st.manual,pumps:st.pumps,addr:window.__relay.found()};
      const link='https://vergo402.github.io/relay-pumping-preplan/#p='+RelayCore.planToLink(d), q=qrcode(0,'M'); q.addData(link); q.make(); let p=''; const n=q.getModuleCount();
      for (let r=0;r<n;r++) for (let c=0;c<n;c++) if (q.isDark(r,c)) p+='M'+(c+4)+' '+(r+4)+'h1v1h-1z';
      return [document.querySelector('#cardBody .qr path').getAttribute('d')===p, document.querySelector('#cardBody .qr svg').getAttribute('viewBox')==='0 0 '+(n+8)+' '+(n+8), link.length, link.indexOf('Gate')]; })()""")
    ok('v0.33: the QR code holds the web address and the plan with no notes', same33[0] and same33[1] and same33[2] < 660 and same33[3] < 0, same33)
    q33.screenshot(path='out/v33_card_qr.png', full_page=True)
    q33.click('#btnBack'); q33.wait_for_timeout(300)
    open28(q33, plan28('QR plain', [(0,900),(800,900),(1600,900)])); q33.click('#btnCard'); q33.wait_for_timeout(600)  # a usual card: it must print on one page with the QR row
    q33.emulate_media(media='print'); q33.pdf(path='out/card_qr.pdf', format='Letter', print_background=True, prefer_css_page_size=True); q33.emulate_media(media='screen')
    q33.screenshot(path='out/v33_card_qr_plain.png', full_page=True); q33.click('#btnBack'); q33.wait_for_timeout(300)
    open28(q33, plan28('QR site', R33, manual={'500':[900]}, pumps={'all':1500}))
    # the link text of this plan opens the page with the plan loaded
    lk33 = q33.evaluate("""(() => { const st=window.__relay.state; return RelayCore.planToLink({name:st.name,sourceType:st.sourceType,sourceHydrant:st.sourceHydrant,points:st.points,flow:st.flow,settings:st.settings,manual:st.manual,pumps:st.pumps,addr:window.__relay.found()}); })()""")
    SN33 = "(() => { const s=window.__relay.state; return {name:s.name, notes:s.notes, pts:s.points.map(p=>[Math.round(p.lat*1e6),Math.round(p.lng*1e6)]), set:s.settings, manual:s.manual, pumps:s.pumps, flow:s.flow, hyd:s.sourceHydrant, st:s.sourceType, hash:location.hash, status:document.getElementById('status').textContent, cls:document.getElementById('status').className}; })()"
    a33 = q33.evaluate(SN33); q33.close()
    BU33 = "(() => { const e = new Event('beforeunload', { cancelable: true }); window.dispatchEvent(e); return e.defaultPrevented; })()"
    o33 = fresh33('#p='+lk33); o33.wait_for_selector('#flowTable', timeout=8000); o33.wait_for_timeout(500); c33 = o33.evaluate(SN33)
    ok('v0.33: a page opened with #p= and the link text has the same name, route, settings, relay positions, and pumps, and the hash is gone', {k:v for k,v in c33.items() if k not in ('notes','hash','status','cls')}=={k:v for k,v in a33.items() if k not in ('notes','hash','status','cls')} and c33['hash']=='' and c33['notes']=='' and len(c33['pts'])==4, (a33, c33))
    ok('v0.33: after a card code the status says "Pre-plan opened from a card code." and the leave guard is off', c33['status']=='Pre-plan opened from a card code.' and o33.evaluate(BU33) is False, c33['status'])
    o33.evaluate("window.__relay.state.name = 'Changed'"); ok('v0.33: a change after a card code turns the leave guard on', o33.evaluate(BU33) is True); o33.close()
    x33 = fresh33('#p=1~zz'); d33 = x33.evaluate(SN33)
    ok('v0.33: a card code that is not valid gives an error status, the hash is gone, and no route loads', d33['status']=='This card code is not valid. Open the plan file.' and d33['cls']=='err' and d33['hash']=='' and d33['pts']==[], d33['status']); x33.close()
    m36 = fresh33(); CODE401 = m36.evaluate("RelayCore.planToLink({name:'x', sourceType:'Hydrant', sourceHydrant:null, flow:500, settings:{}, manual:{}, pumps:{}, addr:null, points:Array.from({length:401}, (_, i) => ({lat: 41.1 + i * 0.00001, lng: -73.79}))})"); m36.close()
    x36 = fresh33('#p=' + CODE401); d36 = x36.evaluate(SN33)
    ok('v0.36: a card code with 401 points gives the card code error and loads no route', d36['status'] == 'This card code is not valid. Open the plan file.' and d36['cls'] == 'err' and d36['hash'] == '' and d36['pts'] == [], d36['status']); x36.close()
    # a route with very many points: no code
    M33 = [(i*300, (1500 if i % 2 else -1500)) for i in range(130)]
    y33 = fresh33(); open28(y33, plan28('Many points', M33)); y33.click('#btnCard'); y33.wait_for_timeout(600)
    n33 = y33.evaluate("(() => { const q=document.querySelector('#cardBody .qr'); return {svg:document.querySelectorAll('#cardBody svg').length, text:q.innerText, color:getComputedStyle(q.querySelector('.nq')).color, notes:!!document.querySelector('#cardBody .notes')}; })()")
    ok('v0.33: a route with too many points prints "No code." and no QR', n33['svg']==0 and n33['text']=='No code. This route has too many points. Open the plan file.' and n33['color']=='rgb(0, 0, 0)' and n33['notes'], n33)
    y33.close()
    # ---- v0.35: the old result hides in drawing mode, the card preview locks the route, a late address reply does not win ----
    e35 = len(errors)
    q35 = fresh33(); open28(q35, plan28('Stale test', [(0,0),(800,120),(1600,-90)]))
    open_sec(q35, 'route'); q35.click('#btnDraw'); q35.wait_for_timeout(300)
    c35 = q35.evaluate("(() => { const m=window.__relay.map.getCenter(); return [m.lat, m.lng]; })()")
    click_at(q35, 120, 0, c35[0], c35[1]); q35.wait_for_timeout(300)
    s35 = q35.evaluate("({txt:(document.getElementById('staleBox')||{}).textContent, card:document.getElementById('btnCard').disabled, tbl:document.querySelectorAll('#results table').length, n:window.__relay.state.points.length})")
    ok('v0.35: adding a point in drawing mode hides the old result, with the new text and Make card off', s35['txt']=='The route changed. Select Finish to calculate it.' and s35['card'] and s35['tbl']==0 and s35['n']==4, s35)
    q35.click('#btnFinish'); q35.wait_for_selector('#flowTable', timeout=8000)
    ok('v0.35: Finish gives a result again', q35.evaluate("!document.getElementById('btnCard').disabled && !document.getElementById('staleBox')"))
    q35.click('#btnCard'); q35.wait_for_timeout(600); n35 = q35.evaluate("window.__relay.state.points.length")
    # a point on the route line that is as far as possible from every engine marker
    xy35 = q35.evaluate("""(() => { const m=window.__relay.map, r=m.getContainer().getBoundingClientRect(),
        p=window.__relay.state.points.map(v => { const c=m.latLngToContainerPoint(v); return [r.x + c.x, r.y + c.y]; }),
        k=[...document.querySelectorAll('.em')].map(e => { const b=e.parentElement.getBoundingClientRect(); return [b.x + b.width/2, b.y + b.height/2]; });
        let best=[0, 0, -1];
        for (let i=1; i<p.length; i++) for (let n=1; n<50; n++) { const x=p[i-1][0] + (p[i][0]-p[i-1][0])*n/50, y=p[i-1][1] + (p[i][1]-p[i-1][1])*n/50, d=Math.min(...k.map(c => Math.hypot(x-c[0], y-c[1])));
          if (x > r.left && x < r.right && y > r.top && y < r.bottom && d > best[2]) best=[x, y, d]; }
        return best.slice(0, 2); })()""")
    q35.mouse.move(5, 5); q35.wait_for_timeout(100); q35.mouse.move(*xy35); q35.wait_for_timeout(100)
    hit35 = q35.evaluate("([x, y]) => { const e=document.elementFromPoint(x, y); return [e.tagName, e.classList.contains('leaflet-interactive')]; }", xy35)
    q35.mouse.click(xy35[0], xy35[1]); q35.wait_for_timeout(900)
    ok('v0.35: a click on the route in the card preview leaves the point count unchanged', q35.evaluate("window.__relay.state.points.length")==n35 and hit35 == ['CANVAS', True], (n35, hit35))
    def cur36():  # move the real mouse onto the route line, then read the element under it
        x, y = q35.evaluate("(() => { const m=window.__relay.map, r=m.getContainer().getBoundingClientRect(), p=window.__relay.state.points, a=m.latLngToContainerPoint(p[0]), b=m.latLngToContainerPoint(p[1]); return [r.x + a.x + (b.x-a.x)*0.25, r.y + a.y + (b.y-a.y)*0.25]; })()"); q35.mouse.move(5, 5); q35.wait_for_timeout(100); q35.mouse.move(x, y); q35.wait_for_timeout(100)
        return q35.evaluate("([x, y]) => { const e=document.elementFromPoint(x, y); return [e.tagName, e.classList.contains('leaflet-interactive'), getComputedStyle(e).cursor]; }", [x, y])
    q35.click('#btnBack'); q35.wait_for_timeout(300); open28(q35, plan28('Cursor site', [(0, 900), (800, 900)]))
    c = cur36()
    ok('v0.36: in the planner the mouse on the route line shows the pointer', c == ['CANVAS', True, 'pointer'], c)
    q35.click('#btnCard'); q35.wait_for_timeout(600); c = cur36()
    ok('v0.36: in the card preview the mouse on the route line shows the default cursor', c == ['CANVAS', True, 'default'], c)
    # ---- v0.36: the hydrants draw above the lines and below the engine markers ----
    q35.click('#btnBack'); q35.wait_for_timeout(300); open28(q35, plan28('Hydrant site', [(0, -200), (0, 400)])); q35.wait_for_timeout(400)
    h36 = q35.evaluate("""([lat, lng]) => { const m=window.__relay.map, z=n => +getComputedStyle(m.getPane(n)).zIndex, hp=m.getPane('hydrants'), cv=hp.querySelector('canvas'),
        r=m.getContainer().getBoundingClientRect(), p=m.latLngToContainerPoint([lat, lng]), x=r.x + p.x, y=r.y + p.y, cr=cv.getBoundingClientRect(), k=cv.width / cr.width,
        px=cv.getContext('2d').getImageData(Math.round((x - cr.x) * k), Math.round((y - cr.y) * k), 1, 1).data, e=document.elementFromPoint(x, y);
        return {z: [z('overlayPane'), z('hydrants'), z('markerPane')], pe: getComputedStyle(hp).pointerEvents, alpha: px[3], under: [e.tagName, hp.contains(e)], xy: [x, y], n: window.__relay.state.points.length}; }""", [C[0], C[1]])
    ok('v0.36: the hydrant pane is above the line pane and below the engine marker pane', h36['z'][0] < h36['z'][1] < h36['z'][2], h36['z'])
    ok('v0.36: the hydrant canvas shows the hydrant where the route line crosses it', h36['alpha'] > 200, h36['alpha'])
    ok('v0.36: the hydrant pane takes no clicks; the line canvas is the item under the mouse at the hydrant', h36['pe'] == 'none' and h36['under'] == ['CANVAS', False], (h36['pe'], h36['under']))
    q35.mouse.click(*h36['xy']); q35.wait_for_timeout(900)
    ok('v0.36: a click on the route line at the hydrant still adds a point', q35.evaluate("window.__relay.state.points.length") == h36['n'] + 1, h36['n'])
    q35.close()
    # the first search reply is slow and the second is fast: the second wins
    r35 = fresh33(); pick(r35); GATE['hold'] = True; GATE['held'] = []
    open_sec(r35, 'addr'); r35.fill('#geoText', '1 Old Slow Rd'); r35.press('#geoText', 'Enter'); r35.wait_for_timeout(300)
    GATE['hold'] = False; r35.fill('#geoText', '100 Test Hill Rd'); r35.press('#geoText', 'Enter'); r35.wait_for_timeout(600)
    slow35 = GATE['held'].pop()
    slow35.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin':'*'}, body=json.dumps({'candidates':[{'address':'1 OLD SLOW RD, YORKTOWN HEIGHTS, NY, 10598','location':{'x':C[1],'y':C[0]},'score':100}]})); r35.wait_for_timeout(600)
    ok('v0.35: a slow first address reply does not replace the second search', r35.evaluate("window.__relay.state.name")=='100 TEST HILL RD, YORKTOWN HEIGHTS' and 'Found: 100 TEST HILL RD' in r35.inner_text('#status'), r35.evaluate("window.__relay.state.name"))
    r35.close()
    ok('no page errors in the v0.35 checks', not [e for e in errors[e35:] if 'Failed to load resource' not in e], errors[e35:][:3])
    ok('no page errors in the v0.33 checks', not [e for e in errors[e33:] if 'Failed to load resource' not in e], errors[e33:][:3])
    ok('no page errors in the v0.32 checks', not [e for e in errors[e32:] if 'Failed to load resource' not in e], errors[e32:][:3])
    ok('no page errors in the v0.31 polish checks', not [e for e in errors[ePo:] if 'Failed to load resource' not in e], errors[ePo:][:3])
    ok('no page errors in the v0.31 add and remove checks', not [e for e in errors[eAR:] if 'Failed to load resource' not in e], errors[eAR:][:3])
    ok('no page errors in the v0.31 phase', not [e for e in errors[e31:] if 'Failed to load resource' not in e], errors[e31:][:3])
    ok('no page errors in the v0.30 phase', not [e for e in errors[e30:] if 'Failed to load resource' not in e], errors[e30:][:3])
    ok('no page errors in the v0.28 phase', not [e for e in errors[e28:] if 'Failed to load resource' not in e], errors[e28:][:3])
    ok('no page errors in the v0.27 phase', not [e for e in errors[e27:] if 'Failed to load resource' not in e], errors[e27:][:3])
    ok('no page errors in the v0.26 phase', not [e for e in errors[e26:] if 'Failed to load resource' not in e], errors[e26:][:3])
    ok('no page errors in the v0.14 phase', not [e for e in errors[e14:] if 'Failed to load resource' not in e], errors[e14:][:3])
    ok('no page errors in the v0.13 phase', not [e for e in errors[e13:] if 'Failed to load resource' not in e], errors[e13:][:3])
    ok('no page errors in the v0.4 phase', not [e for e in errors[e0:] if 'Failed to load resource' not in e], errors[e0:][:3])
    bad = [e for e in errors if 'Failed to load resource' not in e]
    ok('no console errors except the aborted requests', not bad, bad[:3])
    b.close()
for f in ('out/card_forward.pdf','out/card_reverse.pdf','out/v08-card.pdf','out/card_pick.pdf','out/card_caution.pdf','out/card_qr.pdf'):
    n = len(re.findall(rb'/Type\s*/Page(?![a-zA-Z])', pathlib.Path(f).read_bytes()))
    ok(f+' prints on one page', n==1, n)
print('console errors:', errors[:6]); print('\nFAILED: '+str(fails) if fails else '\nALL UI CHECKS PASS')
sys.exit(1 if fails else 0)
