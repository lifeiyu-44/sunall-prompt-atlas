'use strict';
// Read only our stored ZIP layout. No extraction to disk, remote requests or code loading.
window.openAtlasZip=async function(file){
  const fail=()=>{throw Error('请选择用本项目导出的完整本地图册 ZIP。')};
  if(!file||file.size<22||file.size>=2**31)fail();
  const read=async(start,length)=>{
    if(start<0||length<0||start+length>file.size)fail();
    return new DataView(await file.slice(start,start+length).arrayBuffer());
  };
  const end=await read(file.size-22,22);
  if(end.getUint32(0,true)!==0x06054b50||end.getUint32(4,true)!==0||end.getUint16(20,true)!==0)fail();
  const count=end.getUint16(10,true),size=end.getUint32(12,true),start=end.getUint32(16,true);
  if(!count||count>=20000||count!==end.getUint16(8,true)||size>10e6||start+size!==file.size-22)fail();
  const dir=await read(start,size),decoder=new TextDecoder('utf-8',{fatal:true}),map=new Map();
  const mime={jpg:'image/jpeg',jpeg:'image/jpeg',webp:'image/webp',png:'image/png',gif:'image/gif',avif:'image/avif',json:'application/json'};
  let cursor=0,nextMin=0;
  for(let n=0;n<count;n++){
    const u16=i=>dir.getUint16(cursor+i,true),u32=i=>dir.getUint32(cursor+i,true);
    if(cursor+46>size||u32(0)!==0x02014b50||u16(10)!==0||(u16(8)&~0x800)!==0||u32(20)!==u32(24))fail();
    const bytes=u32(24),nameLength=u16(28),offset=u32(42);
    if(nameLength>250||cursor+46+nameLength>size||offset<nextMin)fail();
    const name=decoder.decode(new Uint8Array(dir.buffer,cursor+46,nameLength));
    if(!name.startsWith('sunall-local/')||name.includes('..')||name.includes('\\')||name.includes('\0'))fail();
    const key=name.slice(13);
    const dataPos=offset+30+nameLength;
    if(dataPos+bytes>start||u16(30)||u16(32))fail();
    nextMin=dataPos+bytes;
    if(key==='catalog.json'||/^art\/[a-f0-9]{64}\.(?:png|jpe?g|webp|gif|avif)$/.test(key)){
      if(map.has(key)||bytes>50e6)fail();
      map.set(key,file.slice(dataPos,dataPos+bytes,mime[key.split('.').pop()]));
    }
    cursor+=46+nameLength;
  }
  if(cursor!==size||!map.has('catalog.json'))fail();
  return map;
};

// One selected file per site. The ZIP remains in this browser's IndexedDB.
window.AtlasImport=(()=>{
 const filename=/^art\/[0-9a-f]{64}\.(png|jpe?g|gif|webp|avif)$/;
 const hex=b=>[...new Uint8Array(b)].map(n=>n.toString(16).padStart(2,'0')).join('');
 function storage(action,value){
  return new Promise((resolve,reject)=>{
   const open=indexedDB.open('sunall-prompt-atlas-v1',1);
   open.onupgradeneeded=()=>open.result.createObjectStore('album');
   open.onerror=()=>reject(open.error);
   open.onsuccess=()=>{
    const db=open.result,tx=db.transaction('album',action==='get'?'readonly':'readwrite');
    const tab=tx.objectStore('album');
    const req=action==='put'?tab.put(value,'active'):action==='delete'?tab.delete('active'):tab.get('active');
    tx.oncomplete=()=>{db.close();resolve(req.result)};
    tx.onabort=()=>{db.close();reject(tx.error)};
   };
  });
 }
 async function load(blob,progress){
   const map=await window.openAtlasZip(blob);
   const catalog=map.get('catalog.json');
   if(catalog.size>20e6)throw Error('清单过大');
   const json=JSON.parse(await catalog.text());
   if(json.private!==true||!Array.isArray(json.rows)||!json.rows.length)throw Error('缺少图文数据');
   const ids=new Set(),images=new Set();
   for(const r of json.rows){
     if(r.kind!=='source'||r.author!=='sunall'||!Array.isArray(r.tags)||!Array.isArray(r.images)||
       ![r.id,r.date,r.note,r.category,r.title,r.url,r.prompt,...r.tags].every(t=>typeof t==='string')||
       !r.prompt.trim()||!/^https:\/\/linux\.do\/t\/topic\/[1-9]\d*\/[1-9]\d*$/.test(r.url)||
       !/^\d+-\d+-\d+$/.test(r.id)||!r.id.startsWith(r.url.split('/').slice(-2).join('-')+'-')||
       ids.has(r.id))throw Error('记录编号或来源不匹配');
     ids.add(r.id);
     for(const name of r.images){
       if(typeof name!=='string'||!filename.test(name)||!map.has(name))throw Error('图片与清单不匹配');
       images.add(name);
     }
   }
   if(progress){
     const names=[...images];
     for(let i=0;i<names.length;i+=8){
       await Promise.all(names.slice(i,i+8).map(async n=>{
         const buffer=await map.get(n).arrayBuffer();
         if(hex(await crypto.subtle.digest('SHA-256',buffer))!==n.slice(4,68))throw Error('图片校验失败');
       }));
       progress(Math.min(i+8,names.length),names.length);
     }
   }
   return {rows:json.rows,map,count:images.size};
 }
 const today=()=>new Date(Date.now()+8*3600000).toISOString().slice(0,10);
 function daily(rows){
   const day=Math.floor(Date.parse(today())/86400000),groups=new Map();
   const sorted=rows.filter(r=>r.kind!=='reference'&&!r.tags.includes('方法笔记')).sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0);
   for(const r of sorted){
     if(!groups.has(r.category))groups.set(r.category,[]);
     groups.get(r.category).push(r);
   }
   return [...groups.values()].map(items=>{
    const r=items[day%items.length];
    if(r.kind!=='studio')return r;
    const index=day+r.tile;
    return {...r,title:r.title+' · '+r.ideas[index%4],prompt:r.prompt.replace('{主体}',r.ideas[index%4])+r.accents[index%5]+r.details[index%3],daily:true};
   });
 }
 async function start(callback){
   const db=window.ATLAS,$=id=>document.getElementById(id);
   const select=$('zipPicker'),button=$('upload'),status=$('progress'),forget=$('forget');
   if(db.private){button.hidden=forget.hidden=true;callback(db.rows,null);return}
   let busy=false;
   async function activate(file,fresh){
     busy=true;button.disabled=true;
     try{
       status.textContent=fresh?'正在识别 ZIP…':'正在打开已导入的图册…';
       const pack=await load(file,fresh?(n,total)=>{status.textContent='校验配图 '+n+' / '+total}:null);
       let persisted=true;
       if(fresh){
        try{await storage('put',file.slice(0,file.size,'application/zip'))}
        catch{persisted=false}
       }
       forget.hidden=false;
       button.textContent='更新 ZIP';
       status.textContent='已匹配 '+pack.rows.length+' 条记录 · '+pack.count+' 张图'+(persisted?' · 仅本浏览器可见':' · 当前浏览器空间不足，仅本页可用');
       callback(pack.rows,pack.map);
     }catch(e){
       status.textContent='读取失败，请选用完整的光册 ZIP。原数据未被替换。';
       if(!fresh)forget.hidden=false;
     }finally{busy=false;button.disabled=false}
   }
   button.onclick=()=>{if(!busy){select.value='';select.click()}};
   select.onchange=()=>{if(select.files[0])activate(select.files[0],true)};
   forget.onclick=async()=>{
     if(busy)return;
     try{await storage('delete')}catch{}
     forget.hidden=true;select.value='';button.textContent='上传 ZIP';
     status.textContent='已移除已导入的图册，原 ZIP 保持不变。';callback(db.rows,null);
   };
   window.addEventListener('dragover',e=>e.preventDefault());
   window.addEventListener('drop',e=>{
     e.preventDefault();if(busy)return;
     const file=e.dataTransfer.files[0];
     if(file&&file.name.toLowerCase().endsWith('.zip'))activate(file,true);
   });
   button.disabled=true;
   let stored;
   try{stored=await storage('get')}catch{}
   button.disabled=false;
   if(stored)await activate(stored,false);
 }
 return {start,daily,today};
})();
