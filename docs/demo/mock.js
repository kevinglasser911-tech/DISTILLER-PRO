let ha={enabled:false,host:'',port:1883,user:'',period:15,passwordSet:false,status:0};let appearance='';window.appearancePosts=0;window.haChecks=0;window.haPosts=0;window.fetch=async (u,o={})=>{let d;if(u.includes('/api/appearance')){if(o.method==='POST'){appearance=new URLSearchParams(o.body).get('data');window.appearancePosts++;d={ok:true}}else d={data:appearance}}else if(u.includes('/api/ha/check')){window.haChecks++;ha.status=7;d={status:7,queued:true}}else if(u.includes('/api/ha')){if(o.method==='POST'){window.haPosts++;const b=new URLSearchParams(o.body);ha={...ha,enabled:b.get('enabled')==='1',host:b.get('host'),status:3};d={ok:true}}else d=ha;}else if(u.includes('/api/history/storage'))d={mounted:true,restored:true,failed:false,checkpoints:3,writeMs:15};else if(u.includes('/api/history?'))d={points:Array.from({length:60},(_,i)=>({s:i*30,t1:20+i/10,t2:30,t3:null}))};else if(u.includes('/api/events'))d={uptime:500,events:[{s:450,epoch:1765000000,level:2,text:'Авария'},{s:400,epoch:0,previousBoot:true,level:1,text:'Предупреждение'},{s:300,level:0,text:'Информация'}]};else if(u.includes('/api/diagnostics'))d={uptime:500,heap:50000,historyMounted:true};else if(u.includes('/api/personalization'))d={title:'DISTILLER PRO',subtitle:'Демонстрация',build:'',version:'',theme:0};else if(u.includes('/api/dashboard')){if(o.method==='POST'){const q=new URLSearchParams(o.body);window.mockDashboard={visibleMask:Number(q.get('visibleMask')),order:q.get('order').split(',').map(Number)};d={ok:true};}else d=window.mockDashboard||{visibleMask:63,order:[5,0,3,2,1,4]};}else if(u.includes('/api/settings'))d={revision:1,updateInterval:2000};else return new Response(JSON.stringify({ok:false,error:'Эта операция недоступна в демо-режиме'}),{status:403});return new Response(JSON.stringify(d),{status:200,headers:{'Content-Type':'application/json'}})};;const demoStatus={uptime:500,mode:'ОЖИДАНИЕ',timer:'00:00:00',wifiRssi:-45,heapTotal:200000,heapFree:100000,loopGapMax:200,displaySensorCount:3,sensors:[1,2,3].map(channel=>({channel,name:'Датчик '+channel,monitored:true,required:true,installed:true,found:true,readOk:true,temperature:23+channel,warning:80,alarm:90,state:'НОРМА'})),battery:{ok:true,sensorOk:true,voltage:4,percent:85},smartState:[2,2,2],smartReady:true};

const baseDemo=window.fetch;const startedDemo=Date.now();
const namesDemo=['Куб','Колонна','Охлаждение'];
const baseTempsDemo=[24.6,23.8,22.4];
let haDemo={enabled:false,connected:false};let modeDemo=0, scenarioDemo='normal', testCounterDemo=0, eventsDemo=[{s:440,level:0,text:'Демо: контроллер готов к работе'},{s:320,level:0,text:'Демо: датчики подключены'},{s:160,level:0,text:'Демо: подключение Wi-Fi'}];
const batteryDemo={ok:true,sensorOk:true,voltage:3.92,percent:72,calibration:1,lowVoltage:3.5,chargingDetection:true,revision:1};
let tgDemo={mode:1,mask:23,chat:'123456789',tokenSet:true,keySet:false,state:'ready',botEnabled:true,botCode:200,utcQuarter:12,testState:'idle',queued:0,sent:12,failed:0,dropped:0,maxMs:850,freeHeap:100000,largestBlock:50000,botLastMs:240,botMaxMs:850,lastCode:200,probe:3};
let displayDemo={ok:true,revision:1,theme:0,accent:0,layout:0,brightness:0,autoDim:0,sleepCode:0,returnCode:0,font:0,showIp:1,showWifi:1,showBattery:1,showTimer:1,blinkAlarm:1,animations:1,displaySensors:3,displayPrimaryChannel:0,nightEnabled:0,nightStart:22,nightEnd:7,nightOffset:0};
let hardwareDemo={ok:true,model:0,tab:0,rotation:1,invert:1,activeModel:0,pending:false};
let settingsDemo={revision:1,updateInterval:2000,name1:namesDemo[0],name2:namesDemo[1],name3:namesDemo[2],processMode:0};
let personalDemo={title:'DISTILLER PRO',subtitle:'Демонстрация',build:'',version:'',theme:0};
const replyDemo=(x,status=200)=>new Response(JSON.stringify(x),{status,headers:{'Content-Type':'application/json'}});
function demoElapsed(){return Math.floor((Date.now()-startedDemo)/1000)}
function demoSensors(){return demoStatus.sensors.map((s,i)=>{const warning=scenarioDemo==='warning'&&i===0, lost=scenarioDemo==='lost'&&i===1;return {...s,name:settingsDemo['name'+(i+1)],temperature:lost?null:warning?85.2:Math.round((baseTempsDemo[i]+Math.sin(demoElapsed()/8+i)*.5)*10)/10,found:!lost,readOk:!lost,state:lost?'НЕТ СВЯЗИ':warning?'ВНИМАНИЕ':'НОРМА'};});}
window.demoScenario=function(v){scenarioDemo=v;eventsDemo.unshift({s:500+demoElapsed(),level:v==='normal'?0:1,text:'Демо: '+({normal:'нормальная работа',warning:'превышение порога',lost:'потеря датчика'}[v])});if(typeof update==='function')update();};
window.fetch=async (url,o={})=>{
 const u=String(url),path=u.split('?')[0],post=(o.method||'GET').toUpperCase()!=='GET';
 const b=post?new URLSearchParams(o.body):new URLSearchParams();
 if(path==='https://kevinglasser911-tech.github.io/DISTILLER-PRO/ota/manifest.json')return replyDemo({schema:1,project:'DISTILLER PRO',board:'ESP32-C3',channel:'stable',version:'1.1.36',size:1900000,sha256:'a'.repeat(64),file:'DISTILLER-PRO-V1.1.36-C3.bin',changelog:'Демо: актуальная версия'});
 if(!path.startsWith('/api/'))return replyDemo({ok:false,error:'Внешние запросы отключены'},403);
 switch(path){
 case '/api/status':return replyDemo({...demoStatus,clockEpoch:Math.floor(Date.now()/1000),clockSynced:true,cpuLoad:18+Math.round(4*Math.sin(demoElapsed()/7)),heapFree:116000,heapTotal:200000,wifiRssi:-58,panelIp:'192.0.2.10',uptime:500+demoElapsed(),mode:['ОЖИДАНИЕ','НАГРЕВ','РАБОТА','ЗАВЕРШЕНИЕ'][modeDemo]||'ОЖИДАНИЕ',firmwareVersion:'V1.1.36-C3',modeNumber:modeDemo,modeId:modeDemo,ssid:'Demo Wi-Fi',wifiSsid:'Demo Wi-Fi',ip:'192.0.2.10',staConnected:true,staIp:'192.0.2.10',sensors:demoSensors(),battery:batteryDemo});
 case '/api/web-version':return replyDemo({version:'V1.1.36'});
 case '/api/wifi':if(!post)return replyDemo({ap:false,staConfigured:true,staConnected:true,staIp:'192.0.2.10',ssid:'Demo Wi-Fi',staGateway:'192.0.2.1',trial:false,result:'idle'});break;
 case '/api/history':{
  const elapsed=demoElapsed(),start=Math.floor(elapsed/30);
  const points=Array.from({length:60},(_,idx)=>{
   const i=start+idx;
   return {s:i*30,t1:24.6+Math.sin(i/9)*1.3,t2:23.8+Math.cos(i/11)*.8,t3:22.4+Math.sin(i/12)*.4};
  });
  return replyDemo({bootStart:0,historyNow:1770+elapsed,epochNow:Math.floor(Date.now()/1000),points});
 }
 case '/api/events':return replyDemo({uptime:500+demoElapsed(),events:eventsDemo});
 case '/api/events/clear':eventsDemo=[];return replyDemo({ok:true,persistent:false});
 case '/api/processes':return replyDemo({records:[]});
 case '/api/compare':return replyDemo({runs:[]});
 case '/api/diagnostics':return replyDemo({uptime:500+demoElapsed(),heap:100000,heapTotal:200000,heapFree:100000,wifiRssi:-45,historyMounted:true,loopGapMax:200});
 case '/api/telegram':if(post){tgDemo={...tgDemo,mode:Number(b.get('mode')),mask:Number(b.get('mask')),utcQuarter:Number(b.get('utcQuarter')),botEnabled:b.get('bot')==='1'};return replyDemo({ok:true});}return replyDemo(tgDemo);
 case '/api/telegram/test':if(post){const a=b.get('action');tgDemo={...tgDemo,testState:'pending',testId:++testCounterDemo,testChannel:a==='menu'?254:a==='message'?255:Number(a),queued:1};setTimeout(()=>{tgDemo={...tgDemo,testState:'sent',queued:0,sent:tgDemo.sent+1,testCode:200};},550);return replyDemo({ok:true,id:testCounterDemo});}break;
 case '/api/settings':if(post){for(const k of ['name1','name2','name3','updateInterval'])if(b.has(k))settingsDemo[k]=b.get(k);settingsDemo.revision++;return replyDemo({ok:true});}return replyDemo(settingsDemo);
 case '/api/display':if(post){for(const k of Object.keys(displayDemo))if(b.has(k))displayDemo[k]=Number(b.get(k));displayDemo.revision++;}return replyDemo(displayDemo);
 case '/api/display/hardware':if(post){for(const k of ['model','tab','rotation','invert'])if(b.has(k))hardwareDemo[k]=Number(b.get(k));hardwareDemo.pending=true;}return replyDemo(hardwareDemo);
 case '/api/battery':if(!post)return replyDemo(batteryDemo);break;
 case '/api/personalization':if(post){for(const k of Object.keys(personalDemo))if(b.has(k))personalDemo[k]=k==='theme'?Number(b.get(k)):b.get(k);return replyDemo({ok:true});}return replyDemo(personalDemo);
 case '/api/ota/online':if(post&&b.get('action')!=='check')break;return replyDemo({installed:'V1.1.36-C3',latestVersion:'V1.1.36-C3',version:'V1.1.36-C3',state:'current',available:false,busy:false,auto:false,releases:[],bootId:1,message:'Демо: установлена актуальная версия'});
 case '/api/ota':if(!post)return replyDemo({version:'V1.1.36-C3',busy:false,bootId:1,idle:true,capacity:1966080,powerOk:true,powerFresh:true,storageReady:true});break;
 case '/api/process/mode':if(post){modeDemo=Number(b.get('mode'))||0;return replyDemo({ok:true});}break;
 case '/api/appearance':case '/api/dashboard':case '/api/history/storage':return baseDemo(u,o);
 case '/api/ha/local/config':if(post){haDemo={enabled:b.get('action')==='enable',connected:false};return replyDemo({ok:true,key:haDemo.enabled?'00000000000000000000000000000000':''});}return replyDemo(haDemo);
 case '/api/ha/local/state':return replyDemo({schema:1,id:'000000000000',names:[settingsDemo.name1,settingsDemo.name2,settingsDemo.name3],state:{firmware:'V1.1.36-C3'}});
 }
 return replyDemo({ok:false,error:'В демо-режиме эта операция недоступна. Реальное оборудование не подключено.'},403);
};
// Demo never stores credentials or persists application preferences beyond this tab.
Object.defineProperty(window,'localStorage',{value:(()=>{const m=new Map();return {getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v)),removeItem:k=>m.delete(k)}})()});
