// Drives the page in Chrome against a pretend board. Usage: node browser.js <kit folder> [job...]
const pp=require('puppeteer-core'),fs=require('fs'),zlib=require('zlib'),crypto=require('crypto');
const KIT=require('path').resolve(process.argv[2]),PY=process.env.PYTHON||'python3',SHOTS=process.env.SHOTS;const BASE='http://localhost:8096';const fail=[];const ok=(c,m)=>{console.log((c?'PASS ':'FAIL ')+m);if(!c)fail.push(m)};
(async()=>{
 const b=await pp.launch({...(process.env.CHROME?{executablePath:process.env.CHROME}:{channel:'chrome'}),args:['--no-sandbox','--disable-gpu','--disable-dev-shm-usage'],headless:true});
 const mk=async(path,view)=>{const p=await b.newPage();if(view)await p.setViewport(view);p.reqs=[];p.errs=[];p.on('error',e=>console.log('CRASH',e.message));p.on('request',r=>p.reqs.push(r.url()));p.on('pageerror',e=>p.errs.push(e.message));p.on('console',m=>{if(m.type()==='error')p.errs.push(m.text())});
  await p.evaluateOnNewDocument(fs.readFileSync(__dirname+'/fake-board.js','utf8'));await p.goto(BASE+path,{waitUntil:'networkidle0'});return p};
 // Scroll like a person would: the Messages bar covers whatever is at the bottom of the window.
 const press=async(p,sel)=>{await p.$eval(sel,e=>e.scrollIntoView({block:'center'}));await p.click(sel)};
 const DL=fs.mkdtempSync(require('path').join(require('os').tmpdir(),'kit-'));
 // Press the save button and read the file Chrome really wrote.
 const backup=async p=>{const before=fs.readdirSync(DL);const s=await p.createCDPSession();await s.send('Browser.setDownloadBehavior',{behavior:'allow',downloadPath:DL,browserContextId:undefined});await press(p,'#savebackup');
  for(let i=0;i<50;i++){await new Promise(r=>setTimeout(r,200));const n=fs.readdirSync(DL).find(x=>!before.includes(x)&&/^meshcore-backup-.*\.txt$/.test(x));if(n)return fs.readFileSync(require('path').join(DL,n),'utf8')}return ''};
 const log=p=>p.$eval('#log',e=>e.textContent);
 const idle=async(p,id,t=170000)=>{await p.waitForFunction(i=>!document.getElementById(i).disabled||document.getElementById('err').open,{timeout:t},id)};
 const pick=async(p,re)=>p.evaluate(r=>{const c=[...document.querySelectorAll('#cards button')].find(c=>new RegExp(r,'i').test(c.textContent));c.click();return c.textContent},re);
 const jobs={
 async page(){const p=await mk('/',{width:1200,height:1000});await new Promise(r=>setTimeout(r,500));
  const n=await p.$$eval('#cards button',x=>x.length);ok(n>50,'cards '+n);
  ok(await p.evaluate(()=>fetch('https://mbsmesh.com').then(()=>false,()=>true)),'page cannot fetch outside');
  ok((await p.$$eval('a[href]',a=>a.map(x=>x.href))).every(h=>h.startsWith(BASE)),'no outside links');
  if(SHOTS)await p.screenshot({path:SHOTS+'/page.png'});
  await pick(p,'RAK.?4631');await p.evaluate(()=>document.querySelector('#cards').scrollIntoView());if(SHOTS)await p.screenshot({path:SHOTS+'/nrf.png'});
  await pick(p,'xiao.*nrf52');ok(/^http:\/\/localhost:8096\/boot\/.*sense/.test(await p.$eval('#sensefile',a=>a.href)),'sense file local');
  ok(p.reqs.every(u=>u.startsWith(BASE)||u.startsWith('data:')||u==='https://mbsmesh.com/'),'only local requests ('+p.reqs.length+')');ok(p.errs.every(e=>e.includes('mbsmesh.com')||/ERR_|Failed to fetch/.test(e)),'no page errors '+p.errs.filter(e=>!e.includes('mbsmesh.com')).join(' | '))},
 async repeater(){const p=await mk('/');await press(p,'#agree');await press(p,'#done');await p.type('#name','TEST1');await p.type('#pw','secret');await p.evaluate(()=>window.fakeMode='cli');
  await press(p,'#setup');await new Promise(r=>setTimeout(r,300));await idle(p,'setup');const c=await p.evaluate(()=>window.sent);
  ok(c.includes('set name TEST1 mbsmesh.com')&&c.includes('region home mbs')&&c.includes('set battery.alert on mbs')&&c.includes('password secret')&&c.at(-1)==='reboot','repeater setup, no location');
  ok(!c.some(x=>/^set (lat|lon|prv)/.test(x)),'no location or key sent');
  await press(p,'#verify');await new Promise(r=>setTimeout(r,300));await idle(p,'verify');const l=await log(p);ok(/Done\. ID/.test(l),'verify');
  const f=await backup(p),keys=await p.evaluate(()=>fakeState);ok(f.includes('Private key: '+keys['prv.key'])&&f.includes('\r\npassword secret\r\n')&&f.includes('set guest on')&&f.includes('set name TEST1 mbsmesh.com')&&f.includes('region home mbs'),'repeater backup file saved with key, password and settings');
  ok(c.includes('set guest on'),'guest login turned on');ok(!(await log(p)).includes('secret')&&!(await log(p)).includes(keys['prv.key'].slice(0,16)),'password and private key not in Messages');
  await p.evaluate(()=>{fakeState.guest='off'});await press(p,'#check');await new Promise(r=>setTimeout(r,300));await idle(p,'check');ok(/guest is off/.test(await p.$eval('#results',e=>e.innerText)),'check board flags guest login off');await p.evaluate(()=>{fakeState.guest='on'});
  await press(p,'#check');await new Promise(r=>setTimeout(r,300));await idle(p,'check');const s=await p.$eval('#results',e=>e.innerText);ok(/0 differ/.test(s)&&/not checked for duplicates/.test(s),'check board: '+s.split('\n')[0]);await p.evaluate(()=>document.querySelector('#step2').scrollIntoView());if(SHOTS)await p.screenshot({path:SHOTS+'/config.png'});
  ok(p.reqs.every(u=>u.startsWith(BASE)),'repeater flow local only')},
 async location(){const p=await mk('/thumb');await press(p,'#agree');await press(p,'#done');await p.type('#name','T2');await p.type('#pw','x');await p.type('#lat','43.4195');await p.evaluate(()=>{const o=document.getElementById('delay');o.selectedIndex=[...o.options].findIndex(x=>x.text==='Mobile');window.oldFirmware=true});await p.evaluate(()=>window.fakeMode='cli');
  await press(p,'#setup');await new Promise(r=>setTimeout(r,300));ok(/both latitude/.test(await log(p)),'half a location refused');await p.evaluate(()=>{errread.click();errclose.click()});await p.type('#lon','-83.9508');
  await press(p,'#setup');await new Promise(r=>setTimeout(r,300));await idle(p,'setup');const c=await p.evaluate(()=>window.sent);ok(c.includes('region home thumb')&&c.includes('set lat 43.4195')&&c.includes('set lon -83.9508')&&c.includes('set name T2 thumbmesh.com'),'thumb repeater with location');ok(c.includes('set txdelay 2')&&c.includes('set direct.txdelay 2'),'Mobile uses delays the firmware accepts');ok(/no guest login switch/.test(await log(p)),'older firmware without guest login still finishes')},
 async companion(){const p=await mk('/');await press(p,'#agree');await p.select('#role','companion');await press(p,'#done');await p.type('#name','David T');await p.type('#pin','424242');await p.evaluate(()=>window.fakeMode='cli');
  await press(p,'#setup');await new Promise(r=>setTimeout(r,300));await idle(p,'setup');const c=await p.evaluate(()=>window.sent);ok(c.includes('set radio 910.525,62.5,7,5')&&c.includes('set pin 424242')&&c.at(-1)==='reboot','companion setup');const f=await backup(p),l=await log(p);ok(f.includes('COMPANION BACKUP')&&f.includes('set pin 424242')&&!/Region scope/.test(f),'companion backup file saved, region left blank');ok(!l.includes('424242'),'PIN not in Messages')},
 async dfu(){const p=await mk('/');await press(p,'#agree');await pick(p,'RAK.?4631');await p.evaluate(()=>window.fakeMode='dfu');await press(p,'#dfumode');await new Promise(r=>setTimeout(r,2500));
  await press(p,'#dfuflash');await new Promise(r=>setTimeout(r,300));await idle(p,'dfuflash');const r=await p.evaluate(async()=>({n:dfu.bytes,h:await dfu.hash(),f:picked.textContent,b:document.getElementById('board').value}));
  const m=JSON.parse(fs.readFileSync(KIT+'/site/manifest.json'));const z=KIT+'/site/'+m.dfu[m.boards[r.b]];
  const bin=require('child_process').execFileSync(PY,['-I','-c','import sys,zipfile,json,hashlib;z=zipfile.ZipFile(sys.argv[1]);d=z.read(json.loads(z.read("manifest.json"))["manifest"]["application"]["bin_file"]);print(len(d),hashlib.sha256(d).hexdigest())',z]).toString().trim();
ok(`${r.n} ${await r.h}`===bin,'nRF52 flash bytes identical: '+r.b+' '+bin.slice(0,24))},
 async esp(){const p=await mk('/');await press(p,'#agree');const n=await pick(p,'Heltec.*v3');await p.evaluate(()=>window.fakeMode='esp');
  await press(p,'#flash');await new Promise(r=>setTimeout(r,300));await idle(p,'flash');const r=await p.evaluate(()=>({d:esp.b64(),b:document.getElementById('board').value,l:document.getElementById('log').textContent,ops:esp.ops}));
  const m=JSON.parse(fs.readFileSync(KIT+'/site/manifest.json'));const want=fs.readFileSync(KIT+'/site/'+m.boards[r.b]);let got=Buffer.alloc(0);try{got=zlib.inflateSync(Buffer.from(r.d,'base64'))}catch(e){console.log(e.message)}
  ok(got.subarray(0,want.length).equals(want)&&got.length-want.length<4,'ESP32 flash bytes identical: '+r.b+' '+got.length+'/'+want.length);if(!/Flashed\./.test(r.l))console.log(r.l,JSON.stringify(r.ops));ok(/Flashed\./.test(r.l),'esp done message')}
 };
 const want=process.argv.slice(3);
 for(const [k,f] of Object.entries(jobs))if(!want.length||want.includes(k))await f().catch(e=>ok(false,k+': '+e.message)).then(async()=>{for(const p of (await b.pages()).slice(1))await p.close()});
 await Promise.race([b.close(),new Promise(r=>setTimeout(r,5000))]);console.log(fail.length?'FAILED '+fail.length:'ALL PASS');process.exit(fail.length?1:0)})();
