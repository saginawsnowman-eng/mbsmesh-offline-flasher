// A pretend USB board for the page to talk to: text commands, nRF52 update mode, and ESP32 flashing.
(()=>{
const enc=new TextEncoder(),dec=new TextDecoder();window.sent=[];window.fakeMode='cli';
const state={'public.key':'0769f3ddac93dae40cc11fc1fcdf25a21b26b4fbf145e7447f3e0325cae1a3da',
 // Made up for these tests; never a real board's key.
 'prv.key':'e86d42153a482aaf25daf469616cf65664ee9f6a68b019c35b06557b8911997f44b3cdaa8f79c2560d457d49ac66fe11fb609f3189fcbe3aefe5facaee665242','bluetooth':'on'};
window.fakeState=state;
const slip=a=>{const o=[0xC0];for(const x of a)x===0xC0?o.push(0xDB,0xDC):x===0xDB?o.push(0xDB,0xDD):o.push(x);o.push(0xC0);return new Uint8Array(o)};
const unslip=(st,data,cb)=>{for(const x of data){if(x===0xC0){if(st.f&&st.f.length){cb(new Uint8Array(st.f));st.f=null}else st.f=[]}else if(st.f){if(st.e){st.f.push(x===0xDC?0xC0:0xDB);st.e=0}else if(x===0xDB)st.e=1;else st.f.push(x)}}};
window.dfu={bytes:0,parts:[],hash(){const u=new Uint8Array(this.bytes);let o=0;for(const p of this.parts){u.set(p,o);o+=p.length}return crypto.subtle.digest('SHA-256',u).then(h=>[...new Uint8Array(h)].map(x=>x.toString(16).padStart(2,'0')).join(''))}};
window.esp={parts:[],ops:{},b64(){let s='';for(const p of this.parts)for(let i=0;i<p.length;i+=8192)s+=String.fromCharCode(...p.subarray(i,i+8192));return btoa(s)}};
class Port{
 async open(o){this.baud=o.baudRate;const me=this;let line='';const st={};
  const mk=()=>new ReadableStream({start(c){me.c=c},cancel(){me.readable=me.closed?null:mk()}});this.closed=false;this.readable=mk();
  const out=x=>{try{me.c.enqueue(typeof x==='string'?enc.encode(x):x)}catch{}};
  this.writable=new WritableStream({write(ch){
   if(fakeMode==='cli'){line+=dec.decode(ch);let i;while((i=line.indexOf('\r'))>=0){const t=line.slice(0,i);line=line.slice(i+1);if(t.trim())cli(t,out)}}
   else if(fakeMode==='dfu')unslip(st,ch,f=>{const type=f[4]|f[5]<<8;if(type===4){const d=f.slice(8,-2);dfu.parts.push(d);dfu.bytes+=d.length}
     const seq=f[0]&7;setTimeout(()=>out(slip([((seq+1)%8)<<3,0,0,0,0,0])),0)});
   else unslip(st,ch,f=>espReply(f,out));
  }})}
 async close(){this.closed=true;this.readable=this.writable=null}
 getInfo(){return{usbVendorId:0x10c4,usbProductId:0xea60}}
 async setSignals(x){if(fakeMode==='esp'&&x.requestToSend===false&&!esp.stub)setTimeout(()=>{try{this.c.enqueue(enc.encode('ESP-ROM:esp32s3\r\nboot:0x0 (DOWNLOAD(USB/UART0))\r\nwaiting for download\r\n'))}catch{}},50)} async getSignals(){return{}} addEventListener(){} removeEventListener(){}
}
function cli(t,out){sent.push(t);let r='OK';const g=t.match(/^get (\S+)/),s=t.match(/^set (\S+) ?(.*)$/);
 if(t==='ver')r='v1.19.0.2-fake';else if(window.oldFirmware&&/guest on$/.test(t))r='ERROR unknown';else if(s&&/txdelay$/.test(s[1])&&+s[2]>2)r='Error, must be 0-2';
 else if(t.startsWith('password '))state.password=t.slice(9);else if(g)r=g[1]in state?'> '+state[g[1]]:'ERROR unknown';else if(s){state[s[1]]=s[2];if(s[1]==='battery.alert')state[s[1]]='on '+HOMEv()}
 else if(t==='region')r='\n* F\n midwest F\n  mi F\n   mi-central F\n    '+HOMEv()+'^ F';else if(t==='region home')r='home is '+HOMEv();
 setTimeout(()=>out(t+'\r\n  -> '+r+'\r\n'),5)}
const HOMEv=()=>location.pathname==='/thumb'?'thumb':'mbs';
// ESP32-S3 boot ROM and flasher stub, just enough for esptool-js.
function espReply(f,out){const op=f[1],len=f[2]|f[3]<<8,body=f.slice(8);esp.ops[op]=(esp.ops[op]||0)+1;let val=op===0x08?0x20120707:0,data=[];const stub=esp.stub;
 if(op===0x0a){const a=(body[0]|body[1]<<8|body[2]<<16|body[3]<<24)>>>0;val=a===0x40001000?9:0}
 if(op===0x11)esp.parts.push(body.slice(16));
 if(op===0x06){esp.stub=true}
 const pay=[...data,0,0,...(stub?[]:[0,0])];
 const res=[1,op,pay.length&255,pay.length>>8,val&255,val>>8&255,val>>16&255,val>>>24,...pay];
 const n=op===0x08?8:1;setTimeout(()=>{for(let i=0;i<n;i++)out(slip(res));if(op===0x06)setTimeout(()=>out(slip([...enc.encode('OHAI')])),20)},1)}
Object.defineProperty(navigator,'serial',{value:{requestPort:async()=>new Port(),getPorts:async()=>[],addEventListener(){},removeEventListener(){}}});
})();
