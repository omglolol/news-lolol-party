const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const code=fs.readFileSync('web/app.js','utf8');
const flush=()=>new Promise(resolve=>setImmediate(resolve));

function reader(fetch){
  class Element{
    constructor(){this.children=[];this.value='';this.textContent='';this.hidden=false;this.events={};}
    append(...items){this.children.push(...items);}
    replaceChildren(...items){this.children=items;}
    addEventListener(name,fn){this.events[name]=fn;}
    get firstElementChild(){return this.children[0];}
    get options(){return this.children;}
  }
  const elements=new Map();
  const get=id=>{if(!elements.has(id))elements.set(id,new Element());return elements.get(id);};
  get('source').value='all';
  const timers=new Map(),events={};let interval,id=0;
  const context=vm.createContext({Intl,Date,URL,AbortController,fetch,
    location:{href:'https://news.lolol.party/'},
    document:{hidden:false,getElementById:get,createElement:()=>new Element(),
      createTextNode:text=>({textContent:text}),addEventListener:(name,fn)=>events[name]=fn},
    window:{addEventListener:(name,fn)=>events[name]=fn},
    setTimeout:fn=>{timers.set(++id,fn);return id;},clearTimeout:id=>timers.delete(id),
    setInterval:fn=>{interval=fn;},
  });
  vm.runInContext(code,context);
  return {get,events,timers,tick:()=>interval(),timeout:()=>[...timers.values()][0]()};
}
function edition(stamp=new Date().toISOString()){
  const report={title:'Fresh headline',source:'example',category:'world',language:'en',
    published_at:stamp,url:'https://example.com/story',date_basis:'published'};
  return {updated_at:stamp,articles:[{primary:report,reports:[report]}],
    sources:[{id:'example',name:'Example',website:'https://example.com',language:'en'}],
    source_status:[{id:'example',status:'ok'}],categories:{world:'World'},
    stats:{stored_reports:1,duplicates_consolidated:0}};
}
const response=data=>({ok:true,json:async()=>data});
const hang=signal=>new Promise((resolve,reject)=>signal.addEventListener('abort',()=>reject(Object.assign(new Error('aborted'),{name:'AbortError'}))));

test('an overdue edition warns without claiming a job is running',async()=>{
  const app=reader(async()=>response(edition(new Date(Date.now()-5*3600000).toISOString())));
  await flush();assert.equal(app.get('notice').hidden,false);
  assert.match(app.get('notice').textContent,/updates are delayed/);
  assert.doesNotMatch(app.get('notice').textContent,/refresh runs/);
});

test('a stalled request times out and the next automatic refresh can recover',async()=>{
  let calls=0;
  const app=reader(async(url,{signal})=>++calls===1?hang(signal):response(edition()));
  app.tick();assert.equal(calls,1,'in-flight requests must not overlap');
  app.timeout();await flush();
  assert.match(app.get('notice').textContent,/timed out/);
  app.tick();await flush();
  assert.equal(calls,2);assert.equal(app.get('result-count').textContent,'1 story');
  assert.equal(app.get('notice').hidden,true);assert.equal(app.timers.size,0);
});

test('a stalled response body is also bounded and focus retries',async()=>{
  let calls=0;
  const app=reader(async(url,{signal})=>++calls===1?{ok:true,json:()=>hang(signal)}:response(edition()));
  await flush();app.timeout();await flush();app.events.focus();await flush();
  assert.equal(calls,2);assert.equal(app.get('result-count').textContent,'1 story');
});

test('failed background refresh preserves the edition and filters, then pageshow recovers',async()=>{
  let calls=0;
  const app=reader(async(url,{signal})=>++calls===2?hang(signal):response(edition(new Date(Date.now()+calls).toISOString())));
  await flush();
  app.get('search').value='fresh';app.get('source').value='example';
  const articles=app.get('articles').children;
  app.tick();app.timeout();await flush();
  assert.equal(app.get('articles').children,articles);
  assert.match(app.get('notice').textContent,/last loaded edition is still available/);
  app.events.pageshow();await flush();
  assert.equal(calls,3);assert.equal(app.get('notice').hidden,true);
  assert.equal(app.get('search').value,'fresh');assert.equal(app.get('source').value,'example');
  assert.equal(app.get('result-count').textContent,'1 story');
});
