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
