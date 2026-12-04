// Math test for the relay calculator. It runs the hydraulics code from the built page.
// Usage: node tests/test_core.js "dist/Relay Pumping Pre-plan.html"
// The expected values come from the YHFD chauffeur reference chart (PDF).
const fs=require('fs');
const html=fs.readFileSync(process.argv[2],'utf8');
const m=html.match(/<script id="core">([\s\S]*?)<\/script>/);
const mod={exports:{}}; new Function('module',m[1])(mod); const C=mod.exports;
let fails=0; const ok=(name,cond,info)=>{ console.log((cond?'PASS ':'FAIL ')+name+(info?'  -> '+info:'')); if(!cond) fails++; };
// straight synthetic route heading north; 1 deg lat = 364,812 ft approx by the same haversine
function route(lenFt, zf, step=25, slack=0){ const n=Math.round(lenFt/step); const s=[],z=[]; const dLat=step/(20902260*Math.PI/180);
  for(let i=0;i<=n;i++){ s.push({lat:41.26+i*dLat,lng:-73.80}); z.push(zf(i*step)); } return C.buildProfile(s,z,slack); }
const flat=(L,slack=0)=>route(L,()=>500,25,slack);
const S=(p,gpm,cap,res=20,hose=5,man)=>C.solve(p,{gpm,hose,cap,residual:res},man);
// friction loss is one formula for all flows: C x (GPM/100)^2 for each 100 ft. C is 0.08 (5 inch), 0.2 (4 inch), 0.2 on the total flow (dual 3 inch, 0.8 on half of the flow)
const FLOWS=[500,750,1000,1250,1500,2000], FL={5:[2,4.5,8,12.5,18,32],4:[5,11.25,20,31.25,45,80],3:[5,11.25,20,31.25,45,80]};
for(const h of [5,4,3]) ok(`FL formula hose ${h}: all six flows`, FLOWS.every((q,i)=>Math.abs(C.flPer100(h,q)-FL[h][i])<1e-9), FLOWS.map(q=>C.flPer100(h,q)).join(' '));
ok('FL dual 3in is 0.8 on half of the flow in one line', FLOWS.every(q=>Math.abs(C.flPer100(3,q)-0.8*Math.pow(q/2/100,2))<1e-9));
ok('FL ignores a third argument (old saved basis)', C.flPer100(5,750,'chart')===4.5&&C.flPer100(5,750,'formula')===4.5);
// PDP rounds up to the next 5 PSI. Flat 500 GPM, 5 inch: demand = 20 + 0.02 x hose. The minimum PDP is 50, so the checks sit at 50 and above.
// v0.37: the hose is whole 100 ft lengths (0% slack: the next 100 up), so 1,525 and 1,550 ft lay 1,600 ft, and 1,750 and 1,775 ft lay 1,800 ft.
{ const pd=(ft,gpm=500,res=20,cap=150)=>{ const r=S(flat(ft),gpm,cap,res); return [r.segs[0].req,r.maxPdp]; };
  let [rq,pp]=pd(1500); ok('PDP round up: demand 50.0 gives 50', Math.abs(rq-50)<1e-6&&pp===50, `req ${rq} pdp ${pp}`);
  [rq,pp]=pd(1525); ok('PDP round up: 1,525 ft lays 1,600 ft, demand 52 gives 55', Math.abs(rq-52)<1e-6&&pp===55, `req ${rq} pdp ${pp}`);
  [rq,pp]=pd(1550); ok('PDP round up: 1,550 ft lays 1,600 ft, demand 52 gives 55', Math.abs(rq-52)<1e-6&&pp===55, `req ${rq} pdp ${pp}`);
  [rq,pp]=pd(1750); ok('PDP round up: 1,750 ft lays 1,800 ft, demand 56 gives 60', Math.abs(rq-56)<1e-6&&pp===60, `req ${rq} pdp ${pp}`);
  [rq,pp]=pd(1775); ok('PDP round up: 1,775 ft lays 1,800 ft, demand 56 gives 60', Math.abs(rq-56)<1e-6&&pp===60, `req ${rq} pdp ${pp}`);
  // the old 50.5, 51, and 55 cases cannot occur at 500 GPM now; these keep the same edges of the round up
  [rq,pp]=pd(1500,500,21); ok('PDP round up: demand 51 gives 55 (old 1 PSI tolerance gave 50)', Math.abs(rq-51)<1e-6&&pp===55, `req ${rq} pdp ${pp}`);
  [rq,pp]=pd(1400,1250,20,200); ok('PDP round up: demand 195 with float noise gives 195', rq!==195&&Math.abs(rq-195)<1e-9&&pp===195, `req ${rq} pdp ${pp}`);
  [rq,pp]=pd(500); ok('PDP minimum stays 50: demand 30 gives 50', Math.abs(rq-30)<1e-6&&pp===50, `req ${rq} pdp ${pp}`); }
let p=flat(2600), r=S(p,750,150);
ok('flat 2600ft 750gpm cap150: no relay, PDP 140 (117 + 20 = 137)', r.relays.length===0&&r.maxPdp===140&&!r.over, `relays ${r.relays.length} pdp ${r.maxPdp} hose ${p.h[p.n-1].toFixed(1)}`);
r=S(flat(3000),750,150); ok('flat 3000ft 750gpm cap150: 1 relay', r.relays.length===1&&!r.over, `pdps ${r.segs.map(s=>s.pdp)} at ${r.segs.map(s=>Math.round(s.at))}`);
// chart Max Relay Distance table (20 PSI intake)
// v0.37: the page edge is the largest whole 100 ft length inside the chart value (2,850 gives 2,800; 1,625 gives 1,600; 2,250 gives 2,200; 550 gives 500).
// 0% slack: the edge lays exactly its own length and needs no relay; 25 ft more lays one more length and needs a relay.
const tbl={150:{500:6500,750:2850,1000:1625,1500:700,2000:400},200:{500:9000,750:4000,1000:2250,1500:1000,2000:550}};
for(const cap of [150,200]) for(const q of [500,750,1000,1500,2000]){ const d=Math.floor(tbl[cap][q]/100)*100;
  const a=S(flat(d),q,cap), b=S(flat(d+25),q,cap);
  ok(`chart max relay ${q}gpm @${cap}: ${d}ft is the edge`, a.relays.length===0 && b.relays.length===1, `below ${a.relays.length} (pdp ${a.maxPdp}), above ${b.relays.length}`); }
// worked example: 1500 ft, 120 ft climb
const hill=route(1500,x=>500+120*x/1500);
const hoseLen=hill.h[hill.n-1];
// v0.37: 1,504.8 ft of slope lays 1,600 ft of hose
r=S(hill,750,200); ok('example 750gpm cap200: PDP 155 (152 needed), no relay', r.relays.length===0&&r.maxPdp===155&&r.hoseAll===1600, `pdp ${r.maxPdp} slope ${hoseLen.toFixed(1)} hose ${r.hoseAll} friction ${r.frictionAll.toFixed(1)} climb ${r.climbAll}`);
r=S(hill,750,150); ok('example 750gpm cap150: 152 needed is over 150, so 1 relay', r.relays.length===1&&r.maxPdp<=150&&!r.over, `pdps ${r.segs.map(s=>s.pdp)}`);
r=S(hill,1000,200); ok('example 1000gpm cap200: 1 relay (208 needed)', r.relays.length===1&&!r.over, `pdps ${r.segs.map(s=>s.pdp)} demand ${(r.frictionAll+r.climbAll+20).toFixed(0)}`);
r=S(hill,500,150); ok('example 500gpm cap150: no relay, PDP 115 (112 needed, rounds up)', r.relays.length===0&&r.maxPdp===115, `pdp ${r.maxPdp}`);
// hose pressure limit: 250 PSI for dual 3 inch, 200 for 5 inch. A downhill run with the pump at idle (50 PSI) builds hose pressure from the drop.
{ const mid=route(1000,x=>900-0.45*x), steep=route(1000,x=>900-0.8*x), m3=S(mid,500,150,20,3), m5=S(mid,500,150,20,5), t3=S(steep,500,150,20,3);
  ok('hose limits: 250 for hose 3, 200 for hose 5 and 4', C.hoseMax(3)===250&&C.hoseMax(5)===200&&C.hoseMax(4)===200&&C.LDH_MAX===200);
  ok('hose limit: a run between 200 and 250 PSI flags hose 5 but not hose 3', m5.overLdh===true&&m3.overLdh===false&&m3.peak>201&&m3.peak<250, `hose5 peak ${Math.round(m5.peak)} hose3 peak ${Math.round(m3.peak)}`);
  ok('hose limit: a run above 250 PSI flags hose 3 too', t3.overLdh===true&&t3.peak>251, `peak ${Math.round(t3.peak)}`); }
// intake at each receiving engine >= residual, every hose point >= 10
function check(p,r,res){ let good=true; r.segs.forEach(s=>{ if(s.intake<res-1.01) good=false; }); r.line.forEach(pt=>{ if(pt[1]<C.LINE_MIN-1.01) good=false; }); return good; }
ok('pressures hold on example', check(hill,S(hill,1000,200),20)&&check(hill,S(hill,750,150),20));
// crest: up 150 ft over 1000 ft then down 150 ft over 1000 ft, net zero
const crest=route(2000,x=>x<=1000?500+0.15*x:650-0.15*(x-1000));
r=S(crest,750,150); ok('crest route: PDP covers the high point', check(crest,r,20)&&r.maxPdp>=135, `relays ${r.relays.length} pdps ${r.segs.map(s=>s.pdp)} intakes ${r.segs.map(s=>Math.round(s.intake))}`);
const st=C.stats(crest); ok('stats crest', Math.abs(st.net)<0.5&&Math.abs(st.highAbove-150)<1&&(Math.abs(st.grade-0.15)<0.01||Math.abs(st.grade+0.15)<0.01), JSON.stringify({net:st.net,high:st.highAbove,grade:st.grade}));
// downhill 400 ft drop over 2000 ft: static head > 200
const down=route(2000,x=>900-0.2*x);
r=S(down,500,150); ok('downhill: LDH warning raised', r.overLdh===true&&r.segs[0].pdp===50, `peak ${Math.round(r.peak)} at ${Math.round(r.peakAt)} pdp ${r.segs[0].pdp}`);
// long steep: 4000 ft, 300 ft climb, 1000 gpm cap150 -> several relays; all within cap
const big=route(4000,x=>400+300*x/4000);
r=S(big,1000,150); ok('long steep 1000gpm cap150: multiple relays inside the cap', r.relays.length>=3&&!r.over&&check(big,r,20)&&r.segs.every(s=>s.pdp<=150), `relays ${r.relays.length} pdps ${r.segs.map(s=>s.pdp)}`);
const demand=r.frictionAll+r.climbAll; ok('  engine count is the minimum', r.segs.length===Math.ceil((demand)/(150-20)-1e-6)|| r.segs.length===Math.ceil(demand/130)+0, `demand ${demand.toFixed(0)} segs ${r.segs.length}`);
// manual placement: a bad hand position reports over the limit
r=S(hill,1000,150,20,5,[2]); ok('manual relay near the source: flagged over the limit', r.over===true&&r.auto===false, `pdps ${r.segs.map(s=>s.pdp)}`);
// residual 50
r=S(flat(2000),750,150,50); ok('flat 2000ft 750 intake50: PDP 140 (90 + 50)', r.relays.length===0&&r.maxPdp===140, `pdp ${r.maxPdp}`);
// slack and densify
const pts=[{lat:41.26,lng:-73.80},{lat:41.262,lng:-73.80},{lat:41.262,lng:-73.797}];
const den=C.densify(pts,25,400); const len=C.routeFt(pts);
ok('densify keeps the ends and spacing <= 25ft', den.length>=len/25&&Math.abs(den[den.length-1].lng+73.797)<1e-12&&den.length<=400, `n ${den.length} len ${len.toFixed(0)}`);
const ps=C.buildProfile(den,den.map(()=>300),0.10); ok('10% slack on hose length', Math.abs(ps.h[ps.n-1]-len*1.1)<1, `${ps.h[ps.n-1].toFixed(1)} vs ${(len*1.1).toFixed(1)}`);
const long=C.densify([{lat:41.2,lng:-73.8},{lat:41.3,lng:-73.8}],25,400); ok('densify caps the sample count', long.length<=401, `n ${long.length}`);
// ---- hose load limit: one engine lays each section ----
const SM=(p,gpm,cap,maxSeg,man)=>C.solve(p,{gpm,hose:5,cap,residual:20,maxSeg},man);
const segLens=r=>r.segs.map(s=>Math.round(s.hose));
r=SM(flat(2500),500,150,1000); ok('hose limit: flat 2500ft 500gpm, 1000 ft per engine -> 2 relays', r.relays.length===2&&r.segs.every(s=>s.hose<=1000.01)&&!r.overHose, `sections ${segLens(r)} pdps ${r.segs.map(s=>s.pdp)}`);
// v0.37: whole lengths. The lowest equal PDP for 3 sections lays 900 ft twice; the rest is 700 ft.
ok('  sections are 900, 900, 700 ft at 0, 900, 1,800 ft', segLens(r).join()==='900,900,700'&&r.segs.map(s=>s.at).join()==='0,900,1800'&&r.hoseAll===2500, `${segLens(r)} at ${r.segs.map(s=>s.at)}`);
r=SM(flat(2500),500,150,0); ok('no hose limit: same route, source engine alone', r.relays.length===0);
r=SM(flat(1000),750,150,1000); ok('hose limit: 1000 ft route fits one engine', r.relays.length===0&&!r.overHose, `sections ${segLens(r)}`);
r=SM(flat(1025),750,150,1000); ok('hose limit: 1025 ft route needs a second section', r.relays.length===1, `sections ${segLens(r)}`);
r=SM(hill,1000,200,1000); ok('hose limit: example 1000gpm cap200 keeps 1 relay, both sections under 1000', r.relays.length===1&&r.segs.every(s=>s.hose<=1000.01), `sections ${segLens(r)} pdps ${r.segs.map(s=>s.pdp)}`);
r=SM(big,500,200,1000); ok('hose limit drives the count: 4000ft at 500gpm -> 4+ sections, pressure still inside the cap', r.segs.length>=5&&!r.over&&r.segs.every(s=>s.hose<=1000.01)&&check(big,r,20), `sections ${segLens(r)} pdps ${r.segs.map(s=>s.pdp)}`);
r=SM(flat(2500),500,150,1000,[8]); ok('hand placement that breaks the hose limit is flagged', r.overHose===true&&r.segs[1].overHose===true&&!r.segs[0].overHose, `sections ${segLens(r)}`);
r=SM(flat(2500),500,150,600); ok('600 ft per engine -> every section <= 600', r.segs.every(s=>s.hose<=600.01)&&r.segs.length===5, `sections ${segLens(r)}`);
// ---- v0.37: hose in whole 100 ft lengths ----
// H = max(nearest 100 of G x (1 + s), next 100 up of G x (1 + s/2)), G = ground along the slope, s = slack
[[582,0.1,700],[560,0.1,600],[572,0.1,700],[571,0.1,600],[1046,0.1,1200],[601,0,700],[600,0,600],[600.4,0,600],[0,0,0]]
  .forEach(([G,sl,H])=>ok(`hose100(${G}, ${sl}) = ${H}`, C.hose100(G,sl)===H, C.hose100(G,sl)));
ok('ceil100: next 100 up, 0.5 ft guard', C.ceil100(100.4)===100&&C.ceil100(100.6)===200&&C.ceil100(1)===100);
// flat 575 ft, 10% slack: 632.5 rounds to 600, but 603.75 (half slack) needs 700. Friction 0.02 x 700 = 14. Demand 34 gives PDP 50.
r=C.solve(flat(575,0.1),{gpm:500,hose:5,cap:150,residual:20});
ok('flat 575 ft, 10% slack, 500 GPM: hose 700, friction 14, PDP 50, intake 36', r.segs.length===1&&r.segs[0].hose===700&&Math.abs(r.segs[0].friction-14)<1e-9&&r.maxPdp===50&&Math.abs(r.segs[0].intake-36)<1e-9&&Math.abs(r.frictionAll-14)<1e-9&&r.hoseAll===700, JSON.stringify(r.segs[0]));
// the extra hose spreads evenly over the ground: at 300 ft of ground (sample 12) the line is 50 - 14 x 300/575
ok('  line value at 300 ft of ground is 42.70, at the chart position 330 ft', Math.abs(r.line[12][1]-(50-14*300/575))<1e-6&&Math.abs(r.line[12][0]-330)<0.01, JSON.stringify(r.line[12]));
// flat 2,500 ft, 500 GPM, 150 PSI, 1,000 ft on each engine. 3 sections; the lowest equal PDP lays 900 ft each (850 ft of ground x 1.1 = 935, nearest 900).
r=SM(flat(2500,0.1),500,150,1000);
ok('flat 2,500 ft, 10% slack, 1,000 ft per engine: at 0, 900, 1,800; hose 900 each; hoseAll 2,700', r.segs.map(s=>s.at).join()==='0,900,1800'&&segLens(r).join()==='900,900,900'&&r.hoseAll===2700&&Math.abs(r.frictionAll-54)<1e-9, `at ${r.segs.map(s=>s.at)} hose ${segLens(r)} pdps ${r.segs.map(s=>s.pdp)}`);
r=SM(flat(2500),500,150,1000);
ok('  same route, 0% slack: hose 900, 900, 700', segLens(r).join()==='900,900,700', `${segLens(r)}`);
// 1,500 GPM: 0.18 x 1,000 + 20 = 200 exactly. The 1e-6 in reach keeps this on the limit.
r=S(flat(1000),1500,200); ok('flat 1,000 ft, 1,500 GPM, 200 PSI: no relay, PDP 200', r.relays.length===0&&r.maxPdp===200&&!r.over, `relays ${r.relays.length} pdp ${r.maxPdp}`);
// manual relay at sample 1 (25 ft): 25 ft lays 100 ft; 2,475 ft lays 2,500 ft
r=SM(flat(2500),500,150,1000,[1]);
ok('manual relay at sample 1: hose 100 and 2,500, hoseAll 2,600', segLens(r).join()==='100,2500'&&r.hoseAll===2600&&r.segs[1].at===100&&r.overHose, `${segLens(r)}`);
// sweep: no automatic result is over the PDP or the hose limit, each hose is whole lengths, each at is the running sum
{ const shapes=[['flat 575',L=>500,575],['flat 1525',L=>500,1525],['flat 2500',L=>500,2500],['flat 3000',L=>500,3000],['hill',x=>500+120*x/1500,1500],
    ['crest',x=>x<=1000?500+0.15*x:650-0.15*(x-1000),2000],['down',x=>900-0.2*x,2000],['big',x=>400+300*x/4000,4000],['rolling',x=>500+40*Math.sin(x/300),3000]];
  let n=0, bad=[];
  for(const [nm,zf,L] of shapes) for(const sl of [0,0.1]){ const p=route(L,zf,25,sl);
    for(const gpm of FLOWS) for(const cap of [150,175,185,200]) for(const maxSeg of [0,1000]){
      const r=C.solve(p,{gpm,hose:5,cap,residual:20,maxSeg}), fl=C.flPer100(5,gpm)/100; n++;
      let at=0, good=r.placed&&r.auto&&!r.over&&!r.overHose&&r.maxPdp<=cap;
      r.segs.forEach(s=>{ if(s.at!==at||s.hose%100!==0||s.hose!==C.hose100(p.g[s.to]-p.g[s.from],sl)||s.pdp>cap||(maxSeg&&s.hose>maxSeg)||s.intake<20-1e-6) good=false; at+=s.hose; });
      if(r.hoseAll!==at||Math.abs(r.frictionAll-fl*at)>1e-6||r.line.some(pt=>pt[1]<C.LINE_MIN-1e-6)) good=false;
      if(!good) bad.push(`${nm} s${sl} ${gpm} @${cap} seg${maxSeg}`); } }
  ok(`sweep: ${n} automatic layouts inside the PDP and hose limits, whole lengths, at = running sum`, n===864&&bad.length===0, bad.slice(0,5).join('; ')); }
// ---- v0.3 road draft: nearest road point, simplify, district polygon, draft route ----
// ft east and north of a fixed corner near YHFD; 1 deg lat = 364,812 ft by the same sphere
const KLAT=20902260*Math.PI/180, LAT0=41.27, LNG0=-73.79, KLNG=KLAT*Math.cos(LAT0*Math.PI/180);
const P=(x,y)=>({lat:LAT0+y/KLAT,lng:LNG0+x/KLNG}), LL=(x,y)=>[LNG0+x/KLNG,LAT0+y/KLAT], HY=(x,y,n)=>[LNG0+x/KLNG,LAT0+y/KLAT,n,'YKTWN'];
// nearest point on a path: 50 ft north of a segment that runs 1,000 ft east
let nn=C.nearestOnPaths(P(400,50),[[LL(0,0),LL(1000,0)],[LL(0,500),LL(1000,500)]]);
ok('nearestOnPaths: distance and position on a segment', nn&&nn.path===0&&nn.seg===0&&Math.abs(nn.ft-50)<1&&Math.abs(nn.t-0.4)<0.01&&C.distFt(nn,P(400,0))<1, JSON.stringify(nn));
ok('nearestOnPaths: no paths gives null, a point past the end clamps to the end', C.nearestOnPaths(P(0,0),[])===null&&C.distFt(C.nearestOnPaths(P(1200,0),[[LL(0,0),LL(1000,0)]]),P(1000,0))<1);
// simplify: collinear points go, a corner stays
const sq=[P(0,0),P(0,100),P(0,200),P(0,203),P(100,203)], sp=C.simplify(sq,8);
ok('simplify drops collinear points and keeps the corner', sp.length===3&&sp[0]===sq[0]&&sp[1]===sq[3]&&sp[2]===sq[4]&&C.simplify([sq[0],sq[4]],8).length===2, `kept ${sp.length}`);
// point in polygon: a hole, and the second part of a MultiPolygon
const ring=(a,b)=>[[a,a],[b,a],[b,b],[a,b],[a,a]], poly={type:'Polygon',coordinates:[ring(0,10),ring(4,6)]}, multi={type:'MultiPolygon',coordinates:[[ring(0,10),ring(4,6)],[ring(20,30)]]};
ok('pointInPolygon: inside, outside, and inside a hole', C.pointInPolygon(2,2,poly)&&!C.pointInPolygon(15,5,poly)&&!C.pointInPolygon(5,5,poly));
ok('pointInPolygon: second part of a MultiPolygon', C.pointInPolygon(25,25,multi)&&C.pointInPolygon(2,2,multi)&&!C.pointInPolygon(5,5,multi)&&!C.pointInPolygon(15,15,multi));
// road grid: a narrow U. H1 is the nearest hydrant in a straight line (120 ft) but 800 ft by road. H2 is 200 ft by road.
const roads=[{name:'Left Rd',path:[LL(500,400),LL(500,0)]},{name:'Bottom Rd',path:[LL(500,0),LL(600,0)]},{name:'Right Rd',path:[LL(600,0),LL(600,300)]},{name:'Island Rd',path:[LL(700,300),LL(700,200)]}];
const AD=P(620,300), H1=HY(500,400,'H-1'), H2=HY(610,100,'H-2'), H3=HY(700,300,'H-3'), H5=HY(330,100,'H-5');
let d=C.draftRoute(AD,[H1,H2,H3],roads,{});
ok('draftRoute: picks the hydrant that is shortest by road, not by straight line', d&&d.hydrant[2]==='H-2'&&Math.abs(d.roadFt-200)<2, d&&`${d.hydrant[2]} roadFt ${d.roadFt.toFixed(1)}`);
ok('  water order: first point is the hydrant, last point is the road point near the address (20 ft, short driveway)', d&&d.points[0].lat===H2[1]&&d.points[0].lng===H2[0]&&C.distFt(d.points[d.points.length-1],P(600,300))<1&&d.points.length>=3, d&&`${d.points.length} points`);
ok('  the hydrant on a disconnected road is not selected', d&&d.hydrant[2]!=='H-3'&&C.draftRoute(AD,[H3],roads,{})===null);
ok('  a hydrant more than 150 ft from a road is ignored', C.draftRoute(AD,[H5],roads,{})===null&&C.draftRoute(AD,[H2,H5],roads,{}).hydrant[2]==='H-2'&&C.draftRoute(AD,[H5],roads,{hydMaxFt:200})!==null);
ok('  an address more than 500 ft from a road gives null', C.draftRoute(P(620,1200),[H1,H2],roads,{})===null&&C.draftRoute(P(620,1200),[H1,H2],roads,{addrMaxFt:1000})!==null);
d=C.draftRoute(AD,[H1],roads,{}); const want=C.routeFt([P(500,400),P(500,0),P(600,0),P(600,300)]);
ok('  streets lists the road names used, longest run first', d&&d.hydrant[2]==='H-1'&&d.streets.join()==='Left Rd,Right Rd,Bottom Rd'&&Math.abs(d.roadFt-want)/want<0.01, d&&`${d.streets} roadFt ${d.roadFt.toFixed(1)} want ${want.toFixed(1)}`);
let o={}; C.draftRoute(P(620,1200),[H1,H2],roads,o);
ok('  the reason is road when no road is near the address', o.why==='road', o.why);
o={}; C.draftRoute(AD,[H3],roads,o);
ok('  the reason is hydrant when no hydrant joins by road', o.why==='hydrant', o.why);
// short driveway: an address closer than 100 ft to the road gives a draft that ends on the road
d=C.draftRoute(AD,[H1,H2,H3],roads,{});
ok('draftRoute: address 20 ft from the road ends on the road, shortDrive is true', d&&d.shortDrive===true&&C.distFt(d.points[d.points.length-1],P(600,300))<1&&C.distFt(d.points[d.points.length-1],AD)>15, d&&JSON.stringify(d.points[d.points.length-1]));
const AD99=P(699.5,150), AD100=P(702,150), AD150=P(750,50);
const R2=[{name:'Right Rd',path:[LL(600,0),LL(600,300)]},{name:'Bottom Rd',path:[LL(500,0),LL(600,0)]}];
d=C.draftRoute(P(698.5,150),[H2],R2,{});
ok('  98.5 ft from the road: shortDrive is true', d&&d.shortDrive===true&&C.distFt(d.points[d.points.length-1],P(600,150))<1, d&&`${d.shortDrive}`);
d=C.draftRoute(P(702,150),[H2],R2,{});
ok('  102 ft from the road: the address point stays, shortDrive is false', d&&d.shortDrive===false&&C.distFt(d.points[d.points.length-1],P(702,150))<0.5, d&&`${d.shortDrive}`);
d=C.draftRoute(AD150,[H2],roads,{});
ok('  150 ft from the road: the address point stays', d&&d.shortDrive===false&&C.distFt(d.points[d.points.length-1],AD150)<0.5, d&&`${d.shortDrive} ${d.points.length} points`);
// 1 mile limit: the road path of the chosen draft. A straight road of 5,270 ft drafts, one of 5,290 ft gives null with why far and the feet.
const LONG=ft=>[{name:'Long Rd',path:[LL(0,0),LL(ft,0)]}], HL=HY(0,0,'H-L');
ok('draftRoute: MAX_DRAFT_FT is 5,280', C.MAX_DRAFT_FT===5280);
o={}; d=C.draftRoute(P(5270,0),[HL],LONG(5270),o);
ok('  a road path of 5,270 ft drafts', d&&Math.abs(d.roadFt-5270)<5&&o.why===undefined, d&&d.roadFt);
o={}; d=C.draftRoute(P(5290,0),[HL],LONG(5290),o);
ok('  a road path of 5,290 ft gives null, why far, the hydrant, and the feet', d===null&&o.why==='far'&&o.hydrant[2]==='H-L'&&Math.abs(o.roadFt-5290)<5, JSON.stringify([o.why,o.roadFt]));
// v0.31 pump capacity. NFPA 1901 rating points: 100% to 165 PSI net, 70% at 200, 50% at 250. A straight line between the points.
{ const near=(a,b)=>Math.abs(a-b)<1e-9;
  ok('pumpFrac: the rating points', near(C.pumpFrac(100),1)&&near(C.pumpFrac(150),1)&&near(C.pumpFrac(165),1)&&near(C.pumpFrac(200),0.7)&&near(C.pumpFrac(250),0.5)&&near(C.pumpFrac(300),0.5));
  ok('pumpFrac: a straight line between the points', near(C.pumpFrac(182.5),0.85)&&near(C.pumpFrac(225),0.6), `${C.pumpFrac(182.5)} ${C.pumpFrac(225)}`);
  const R=(gpm,pdps)=>({gpm,segs:pdps.map(pdp=>({pdp}))});
  let k=C.pumpCheck(R(1500,[185,120]),{},20,20);
  ok('pumpCheck: no data gives no check', k.known===0&&!k.all&&!k.over&&k.engines.every(e=>e.rating===0&&!e.over)&&k.attack.rating===0);
  k=C.pumpCheck(R(1500,[185,185,120]),{all:1500},20,20);
  ok('pumpCheck: PDP 185 with 20 PSI intake is 165 net, 100% of the rating', k.all&&!k.over&&k.engines[0].net===165&&k.engines[0].cap===1500, JSON.stringify(k.engines[0]));
  k=C.pumpCheck(R(1500,[195,195,120]),{all:1500},20,20);
  ok('pumpCheck: PDP 195 is 175 net, about 1,370 GPM of 1,500, over', k.over&&k.engines[0].cap===1370&&k.engines[0].over&&k.engines[1].over&&!k.engines[2].over&&!k.attack.over, JSON.stringify(k.engines.map(e=>e.cap)));
  k=C.pumpCheck(R(1500,[200,120]),{all:1500},20,0);
  ok('pumpCheck: a source intake of 0 gives the PDP as the net pressure', k.engines[0].net===200&&k.engines[0].cap===1050&&k.engines[1].net===100, JSON.stringify(k.engines[0]));
  k=C.pumpCheck(R(1500,[120,120,120]),{all:1500,s:2000,r:1250,a:1000},20,20);
  ok('pumpCheck: source, relay, and attack values replace the common value', k.engines[0].rating===2000&&!k.engines[0].over&&k.engines[1].rating===1250&&k.engines[1].over&&k.engines[2].over&&k.attack.rating===1000&&k.attack.over&&k.over);
  k=C.pumpCheck(R(1250,[120,120]),{s:1250},20,20);
  ok('pumpCheck: data for one engine only is known 1, not all', k.known===1&&!k.all&&!k.over&&k.engines[1].rating===0&&k.attack.rating===0);
  k=C.pumpCheck(R(1250,[120]),{all:1250},20,20);
  ok('pumpCheck: a flow equal to the rating is not over', !k.over&&k.all&&k.engines[0].cap===1250&&!k.attack.over);
  // the automatic layout holds each PDP at a value where the pump gives the flow
  ok('pumpNetMax is the reverse of pumpFrac', [1,0.9,0.85,0.7,0.6].every(f=>near(C.pumpFrac(C.pumpNetMax(f)),f))&&C.pumpNetMax(0.5)===Infinity&&C.pumpNetMax(1)===165);
  ok('pumpCap: 1,500 pump, 1,500 flow: 185 at a hydrant (20 PSI intake), 165 at a draft site', C.pumpCap(200,1500,1500,20)===185&&C.pumpCap(200,1500,1500,0)===165&&C.pumpCap(150,1500,1500,0)===150);
  ok('pumpCap: 1,500 pump, 1,250 flow at a draft site: 180 (184.4 rounds down)', C.pumpCap(200,1500,1250,0)===180, C.pumpCap(200,1500,1250,0));
  ok('pumpCap: no rating, a flow above the rating, or a low flow gives the setting', C.pumpCap(200,0,1500,20)===200&&C.pumpCap(200,1250,1500,20)===200&&C.pumpCap(200,1500,1000,0)===200&&C.pumpCap(200,2000,1000,0)===200);
  const PS=(p,gpm,cap,pumps,srcIntake)=>C.solve(p,{gpm,hose:5,cap,residual:20,pumps,srcIntake});
  { const p1=flat(3000); let a=S(p1,1500,200), b=PS(p1,1500,200,{},20), c=PS(p1,1500,200,{all:2500},20);
    ok('solve: empty pump data gives the same result', JSON.stringify(a)===JSON.stringify(b));
    ok('solve: a pump with no limit at this flow gives the same result', JSON.stringify(a)===JSON.stringify(c)); }
  { // 1,500 GPM, 5 inch: 18 PSI per 100 ft. One engine at 200 PSI lays 1,000 ft, at 185 PSI 900 ft, at 165 PSI 800 ft (whole lengths).
    const p2=flat(1950); let a=S(p2,1500,200), b=PS(p2,1500,200,{all:1500},20), kb=C.pumpCheck(b,{all:1500},20,20);
    ok('solve: 1,500 GPM pumps at maximum PDP 200 need one more relay engine', a.relays.length===1&&b.relays.length===2&&b.maxPdp<=185&&!kb.over, `${a.relays.length} ${b.relays.length} pdp ${b.segs.map(s=>s.pdp)}`);
    const p3=flat(1800); a=PS(p3,1500,185,{all:1500},20); b=PS(p3,1500,185,{all:1500},0); const k3=C.pumpCheck(b,{all:1500},20,0);
    ok('solve: at a draft site the source engine stays at 165 or lower, the relays at 185', a.relays.length===1&&b.relays.length===2&&b.segs[0].pdp<=165&&!k3.over, `${a.segs.map(s=>s.pdp)} | ${b.segs.map(s=>s.pdp)}`);
    a=S(p2,2000,200); b=PS(p2,2000,200,{all:1500},20); const k4=C.pumpCheck(b,{all:1500},20,20);
    ok('solve: a flow above the rating keeps the layout, and the check says above', JSON.stringify(a)===JSON.stringify(b)&&k4.over&&k4.above&&k4.engines[0].above);
    b=PS(p2,1500,200,{all:1500},20); const man=C.solve(p2,{gpm:1500,hose:5,cap:200,residual:20,pumps:{all:1500}},a.relays.length?[S(p2,1500,200).relays[0]]:[]), km=C.pumpCheck(man,{all:1500},20,20);
    ok('solve: a layout set by hand keeps its positions, and the check can be over but not above', man.relays.length===1&&km.over&&!km.above, `${man.segs.map(s=>s.pdp)}`); }
  const p0=flat(3000), a0=JSON.stringify(S(p0,1000,185)); C.pumpCheck(S(p0,1000,185),{all:750},20,20);
  ok('pumpCheck does not change a solve result', JSON.stringify(S(p0,1000,185))===a0); }
// v0.33: the card code. A plan goes to link text and back. Points keep 6 decimals.
{ const r6=x=>Math.round(x*1e6)/1e6, SAFE=/^[A-Za-z0-9\-_.~%]*$/;
  const base=()=>({name:'Gate 4, Oak Rd',sourceType:'Hydrant',sourceHydrant:{num:'T-101',code:'YKTWN'},flow:1250,settings:{hose:5,cap:185,residual:20,slack:10,hosePerEngine:1000,lay:'reverse',district:253},
    manual:{'500':[100,1200],'1250':[]},pumps:{all:1500,s:0,r:0,a:2000},addr:{lat:41.27123,lng:-73.78456,label:'100 Oak Rd, Yorktown Heights'},
    points:[{lat:41.27,lng:-73.78},{lat:41.271234,lng:-73.781999},{lat:41.2705,lng:-73.7841},{lat:41.2699,lng:-73.7795},{lat:-33.865143,lng:151.2099}]});
  const same=(d)=>{ const e=C.linkToPlan(C.planToLink(d)); const x=JSON.parse(JSON.stringify(d)); x.points=x.points.map(p=>({lat:r6(p.lat),lng:r6(p.lng)})); x.addr=x.addr&&{lat:r6(x.addr.lat),lng:r6(x.addr.lng),label:x.addr.label}; return require('util').isDeepStrictEqual(e,x); };
  const a=base(); ok('card code: a full plan makes the same plan again (negative changes, south and east points)', same(a), C.planToLink(a));
  ok('card code: the text starts with 1~ and uses only safe characters', /^1~/.test(C.planToLink(a))&&SAFE.test(C.planToLink(a)));
  const b={name:'',sourceType:'',sourceHydrant:null,flow:750,settings:{hose:3,cap:150,residual:50,slack:0,hosePerEngine:500,lay:null,district:null},manual:{},pumps:{all:0,s:0,r:0,a:0},addr:null,points:[]};
  ok('card code: empty optional fields and no points make the same plan again', same(b), C.planToLink(b));
  const c=base(); c.name='A~B #1 é中 !\'()* %7E / ?'; c.addr.label='Café ~ Rd # 5'; c.sourceHydrant={num:'~1',code:'#x y'};
  const lc=C.planToLink(c); ok('card code: ~ # space and non-ASCII in text come back, and no raw ~ is inside a field', same(c)&&lc.split('~').length===19&&SAFE.test(lc)&&!/[ #!'()*]/.test(lc), lc);
  const d=base(); d.points=[{lat:41.2,lng:-73.7},{lat:41.2,lng:-73.7}]; ok('card code: two equal points (change 0) come back', same(d));
  const big=base(); big.points=[{lat:0,lng:0},{lat:-0.000001,lng:179.999999},{lat:89.999999,lng:-180}]; ok('card code: points at the edges of the world come back', same(big));
  const rnd=base(); rnd.points=[]; let la=41.27,ln=-73.78; for(let i=0;i<20;i++){ la+=(Math.sin(i*1.7)*0.0007); ln+=(Math.cos(i*2.3)*0.0009); rnd.points.push({lat:la,lng:ln}); }
  ok('card code: a 20-point plan comes back', same(rnd)); ok('card code: a 20-point plan is under 660 characters with the web address', ('https://vergo402.github.io/relay-pumping-preplan/#p='+C.planToLink(rnd)).length<660, ('https://vergo402.github.io/relay-pumping-preplan/#p='+C.planToLink(rnd)).length);
  { let seed=7, good35=true; const rn=()=>{ seed=(seed*1103515245+12345)%2147483648; return seed/2147483648; };
    for(let k=0;k<300&&good35;k++){ const d=base(); d.points=[]; let la=41.27+rn()*0.01, ln=-73.79+rn()*0.01, n=2+Math.floor(rn()*8); for(let i=0;i<n;i++){ la+=(rn()-0.5)*0.004; ln+=(rn()-0.5)*0.004; d.points.push({lat:la,lng:ln}); }
      good35=require('util').isDeepStrictEqual(C.densify(C.roundPts(d.points),25,400), C.densify(C.linkToPlan(C.planToLink(d)).points,25,400)); }
    ok('card code: the page samples the same points as the card code gives (300 random routes)', good35); }
  const thr=t=>{ try{ C.linkToPlan(t); return false; }catch(e){ return e instanceof Error; } };
  const good=C.planToLink(a);
  const many=n=>{ const d=base(); d.points=Array.from({length:n},(_,i)=>({lat:41.27+i*0.00001,lng:-73.78})); return C.planToLink(d); };
  const no=t=>{ try{ C.linkToPlan(t); return false; }catch(e){ return e.message==='This is not a card code.'; } };
  ok('card code: 400 points are accepted and 401 points are refused', C.linkToPlan(many(400)).points.length===400&&no(many(401)));
  const far=base(); far.points=[{lat:41.27,lng:-73.78},{lat:90.000001,lng:-73.78}]; ok('card code: a point out of range is refused', no(C.planToLink(far)));
  const g={lat:41.27,lng:-73.78};
  [['lng 180.000001',{lat:41.1,lng:180.000001}],['a text coordinate',{lat:'41.1',lng:-73.78}],['no lng',{lat:41.1}],['NaN',{lat:NaN,lng:-73.78}],['Infinity',{lat:41.1,lng:Infinity}],['a null entry',null]]
    .forEach(([n,p])=>ok('route points: '+n+' is bad', C.ptsBad([g,p])===true));
  ok('route points: lat 90 with lng -180 is good', C.ptsBad([g,{lat:90,lng:-180}])===false);
  ok('card code: text that is not format 1 throws', thr('')&&thr('abc')&&thr('2'+good.slice(1))&&thr('1~a~b'));
  ok('card code: a bad escape, a bad point character, a cut point, and a bad number throw', thr(good.replace(/^1~[^~]*/,'1~%E0%A4%A'))&&thr(good+'*')&&thr(good+'g')&&thr(good.replace('~1250~','~x~')));
}
console.log(fails?`\n${fails} FAILED`:'\nALL PASS'); process.exit(fails?1:0);
