'use strict';
const $=id=>document.getElementById(id);
let entries=[],lib=false,selected;
const supported=window.isSecureContext && 'serial' in navigator;
function update(){
  selected=entries.find(x=>x.tag===$('versions').value);
  $('ack').disabled=!selected||!supported;
  $('factory').hidden=!selected;
  if(selected){$('metadata').textContent=`Полный образ: ${(selected.size/1048576).toFixed(2)} МБ · SHA-256: ${selected.sha256}`; $('factory').href=selected.bin;$('factory').download=`DISTILLER-PRO-V${selected.version}-factory.bin`;$('installer').setAttribute('manifest',selected.manifest);}
  else {$('metadata').textContent='';$('factory').removeAttribute('href');}
  const ready=!!selected&&supported&&lib&&$('ack').checked;
  $('installer').hidden=!ready;$('waiting').hidden=ready;
}
$('versions').addEventListener('change',()=>{$('ack').checked=false;update();});$('ack').addEventListener('change',update);
$('browser').textContent=supported?'Поддержка Web Serial обнаружена.':'Для прошивки нужен Chrome или Edge на компьютере и HTTPS. Скачивание BIN доступно и в других браузерах.';
(async()=>{
  try{
    const r=await fetch('versions.json',{cache:'no-store'});if(!r.ok)throw Error('HTTP '+r.status);const data=await r.json();
    if(!Array.isArray(data.versions))throw Error('Неверный каталог');
    entries=data.versions.filter(x=>x&&/^[vV]\d+\.\d+\.\d+$/.test(x.tag)&&x.version===x.tag.slice(1)&&x.version!=='1.1.18'&&x.manifest===`firmware/${x.tag}/manifest.json`&&x.bin===`firmware/${x.tag}/DISTILLER_Pro.factory.bin`&&Number.isInteger(x.size)&&x.size>=98304&&x.size<=4194304&&/^[a-f0-9]{64}$/.test(x.sha256)).sort((a,b)=>{const av=a.version.split('.').map(Number),bv=b.version.split('.').map(Number);return bv[0]-av[0]||bv[1]-av[1]||bv[2]-av[2];}).slice(0,3);
    $('versions').replaceChildren();
    for(const [i,x] of entries.entries()){const o=document.createElement('option');o.value=x.tag;o.textContent=`V${x.version}${i===0?' — актуальная':x.version==='1.1.22'?' — восстановление':' — резервная'}`;$('versions').append(o);}
    if(!entries.length){const o=document.createElement('option');o.textContent='USB-образ ещё не опубликован';$('versions').append(o);$('status').textContent='Прошивка станет доступна после успешной сборки и публикации полного USB-образа.';}
    else {$('versions').disabled=entries.length<=1;$('status').textContent='По умолчанию выбрана актуальная версия. Резервные образы — только для восстановления. Для обычного обновления используйте OTA.';}
    update();
  }catch(e){$('versions').replaceChildren(new Option('Каталог недоступен'));$('status').textContent='Не удалось загрузить каталог. Повторите позже или откройте релизы.';update();return;}
  if(!supported||!entries.length)return;
  try{const script=document.createElement('script');script.type='module';script.src='https://unpkg.com/esp-web-tools@10.1.0/dist/web/install-button.js?module';await new Promise((ok,fail)=>{script.onload=ok;script.onerror=fail;document.head.append(script);});await customElements.whenDefined('esp-web-install-button');lib=true;update();}
  catch(e){$('browser').textContent='Не удалось загрузить ESP Web Tools. Проверьте интернет или скачайте полный BIN.';}
})();
