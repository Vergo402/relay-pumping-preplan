// Test for the report helper. It runs helper/Code.gs with stand-ins for the Google services.
// Usage: node tests/test_helper.js
const fs=require('fs'), path=require('path'), vm=require('vm');
const src=fs.readFileSync(path.join(__dirname,'..','helper','Code.gs'),'utf8');
let fails=0; const ok=(name,cond,info)=>{ console.log((cond?'PASS ':'FAIL ')+name+(info?'  -> '+info:'')); if(!cond) fails++; };
const TODAY='2026-12-03';
// one new helper for each case. github(): returns a status number, or throws.
function run(github, body={text:'The map is blank'}, start={}){
  const props=Object.assign({},start), log={held:0,unlocked:0,fetches:0,payload:null};
  const write=o=>{ if(!log.held) log.unlocked++; Object.assign(props,o); };
  const box={
    PropertiesService:{getScriptProperties:()=>({getProperty:k=>k in props?props[k]:null, setProperty:(k,v)=>write({[k]:v}), setProperties:write})},
    LockService:{getScriptLock:()=>({waitLock:()=>{log.held++;}, releaseLock:()=>{log.held--;}})},
    Utilities:{formatDate:()=>TODAY},
    ContentService:{MimeType:{JSON:'json'}, createTextOutput:s=>({setMimeType(){return this;}, s})},
    UrlFetchApp:{fetch:(url,o)=>{ log.fetches++; log.payload=JSON.parse(o.payload); const g=github(props), code=g.code||g, text=g.text||(code===201?'{"number":7,"html_url":"u"}':'no');
      return {getResponseCode:()=>code, getContentText:()=>text}; }}
  };
  vm.createContext(box); vm.runInContext(src,box);
  const answer=JSON.parse(box.doPost({postData:{contents:typeof body==='string'?body:JSON.stringify(body)}}).s);
  return {answer,props,log,locks:log.held===0&&log.unlocked===0};
}
const down=()=>{ throw new Error('no network'); };
const show=r=>JSON.stringify(r.answer)+' count '+r.props.count;

let r=run(()=>201);
ok('good report: the count is 1', r.answer.ok===true&&r.props.count==='1'&&r.locks, show(r));
r=run(()=>500);
ok('GitHub refuses: the count is 0 and the answer is "not ok"', JSON.stringify(r.answer)==='{"ok":false,"why":"github","code":500}'&&r.props.count==='0'&&r.locks, show(r));
r=run(down);
ok('fetch throws: the count is 0', r.answer.ok===false&&r.answer.why==='error'&&r.props.count==='0'&&r.locks, show(r));
r=run(()=>201, undefined, {day:TODAY,count:'20'});
ok('at the limit: refused, no fetch, the count stays 20', r.answer.why==='limit'&&r.props.count==='20'&&r.log.fetches===0&&r.locks, show(r));
r=run(p=>{ p.count='6'; return 500; }, undefined, {day:TODAY,count:'3'});
ok('a second report during the fetch: only one is given back', r.props.count==='5'&&r.locks, show(r));
r=run(p=>{ p.day='2026-12-04'; p.count='2'; return 500; });
ok('a new day during the fetch: the new count does not change', r.props.count==='2'&&r.locks, show(r));
r=run(p=>{ p.count='0'; return 500; });
ok('the count never goes below 0', r.props.count==='0', show(r));
for(const [n,b] of [['trap field',{website:'x',text:'a'}],['no text',{text:' '}],['bad JSON','{']]){
  r=run(()=>201, b, {day:TODAY,count:'4'});
  ok(n+': the count does not change', r.props.count==='4'&&r.log.fetches===0&&r.locks, show(r));
}
r=run(()=>({code:201,text:'no'}));
ok('GitHub accepts but its answer is not JSON: the count stays 1', r.answer.why==='error'&&r.props.count==='1'&&r.locks, show(r));
r=run(()=>201);
ok('issue body: "Page: not given" with no page field', r.log.payload.body.includes('\nPage: not given\n'));
r=run(()=>201, {text:'a', page:'New Canaan'});
ok('issue body: "Page: <name>" with a page field', r.log.payload.body.includes('\nPage: New Canaan\n'));

console.log(fails?`\n${fails} FAILED`:'\nALL PASS'); process.exit(fails?1:0);
