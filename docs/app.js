'use strict';
(() => {
  const $ = id => document.getElementById(id);
  const el = (name, cls, text) => {
    const node = document.createElement(name);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const paths = {
    folder:'M3 7V5h6l3 3h9v12H3V7m9 4v6m-3-3h6',
    github:'M9 22v-4c-4 1-4-2-6-2m12 6v-4c0-1-.15-1.7-1-2.4 3.4-.4 7-1.7 7-7A5.5 5.5 0 0 0 19.5 5c.4-1.2.4-2.2 0-3.3C18 1.7 16 3 15.4 3.4a14 14 0 0 0-6.8 0C8 3 6 1.7 4.5 1.7c-.4 1.1-.4 2.1 0 3.3A5.5 5.5 0 0 0 3 8.6c0 5.3 3.6 6.6 7 7-.85.7-1 1.4-1 2.4',
    search:'M19 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0m-2 6 5 5',
    heart:'M20.8 4.8a5.7 5.7 0 0 0-8 0l-.8.9-.8-.9a5.7 5.7 0 0 0-8 8L12 21l8.8-8.2a5.7 5.7 0 0 0 0-8Z',
    copy:'M10 9h9q2 0 2 2v8q0 2-2 2h-9q-2 0-2-2v-8q0-2 2-2ZM4 15H3V3h12v2',
    x:'m6 6 12 12M6 18 18 6',
    sort:'M7 4v16m-4-4 4 4 4-4m6 4V4m-4 4 4-4 4 4',
    eye:'M2 12Q12-3 22 12 12 27 2 12Zm13 0a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
    hide:'m3 3 18 18M9 5Q16 3 22 12l-2.5 3M5 8l-3 4q6 9 14 6m-7-7q-1 5 4 4',
    image:'M3 4h18v16H3ZM4 17l5-5 4 4 3-3 5 5M16 9h.01',
    check:'m4 12 5 5L20 6',
    external:'M13 4h7v7M20 4 9 15m9-1v6H4V6h6',
    prev:'m15 5-7 7 7 7',next:'m9 5 7 7-7 7',
    shuffle:'M3 6h3c4 0 8 12 12 12h3m-3-3 3 3-3 3M3 18h3c1.5 0 2.5-1.3 4-3m4-6c1.5-2 2.5-3 4-3h3m-3-3 3 3-3 3'
  };
  function icon(type) {
    const ns='http://www.w3.org/2000/svg';
    const svg=document.createElementNS(ns,'svg'), path=document.createElementNS(ns,'path');
    for (const [k,v] of Object.entries({viewBox:'0 0 24 24',class:'ico-'+type,fill:'none',stroke:'currentColor','stroke-width':'1.8','stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':'true'})) svg.setAttribute(k,v);
    path.setAttribute('d',paths[type]); svg.append(path); return svg;
  }
  document.querySelectorAll('[data-icon]').forEach(n=>n.append(icon(n.dataset.icon)));
  const btn=(cls,text,fn,shape)=>{
    const b=el('button',cls); if(shape)b.append(icon(shape));
    b.append(text); b.onclick=fn; return b;
  };
  const pressed=(b,on)=>b.setAttribute('aria-pressed',String(on));
  const keys = (list)=>[...new Set(list)];
  const db=window.ATLAS;
  let timer;
  function say(msg){
    const dialog=document.querySelector('dialog[open]');
    (dialog||document.body).append($('toast')); $('toast').textContent=msg;
    clearTimeout(timer); timer=setTimeout(()=>{$('toast').textContent=''},2600);
  }
  if(!db || !Array.isArray(db.rows)){
    $('intro').textContent='目录读取失败，请确保 catalog.js 与网页一起保存。';
    $('empty').hidden=false; $('emptyTitle').textContent='暂时无法打开图册';
    $('reset').textContent='重新读取'; $('reset').onclick=()=>location.reload();return;
  }
  let rows=db.rows, mode=db.private?'source':'studio', cat='', query='', newest=true, limit=18, show=true;
  let active, activePic;
  let favorites;
  try {favorites=new Set(JSON.parse(localStorage.getItem('atlas:favorites')||'[]'))} catch { favorites=new Set() }
  let files=null,urls=new Map();
  const isLocal=()=>db.private||!!files;
  const isHidden=r=>isLocal()&&r.kind==='source'&&!show;
  const method=r=>r.kind==='source'&&r.tags.includes('方法笔记');
  let filterType='';
  const byMode=()=>mode==='pick'?picks():rows.filter(r=>mode==='stars'?favorites.has(r.id):mode==='daily'?r.kind==='studio':mode==='reference'?r.kind==='reference':r.kind===mode);
  function topics(){
    const select=$('topic'), prev=select.value;
    $('byPost').hidden=mode!=='source';
    if(mode!=='source'){select.replaceChildren();return}
    const groups=new Map();
    for(const r of byMode()){
      const id=r.url.split('/')[5];
      if(!groups.has(id))groups.set(id,[]);
      groups.get(id).push(r);
    }
    select.replaceChildren(new Option('全部话题（'+groups.size+'）',''));
    for(const [id,list] of groups){
      const title=list[0].note.split(' · 第 ')[0].replace(/^【[^】]+】/,'');
      select.add(new Option(list[0].date+'　'+title+'（'+list.length+' 段）',id));
    }
    if(groups.has(prev))select.value=prev;
  }
  let day=AtlasImport.today(),dayNo=Math.floor(Date.parse(day)/86400000);
  function picks(){
    const groups=new Map();
    for(const r of rows.filter(x=>x.kind==='source'&&!method(x)).sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0)){
      if(!groups.has(r.category))groups.set(r.category,[]);
      groups.get(r.category).push(r);
    }
    return [...groups.values()].map(v=>v[dayNo%v.length]);
  }
  const subject=r=>mode==='daily'?r.ideas[(dayNo+r.tile)%r.ideas.length]:r.subject;
  function prompt(r,value){
    if(r.kind!=='studio')return r.prompt;
    const n=dayNo+r.tile;
    const extra=mode==='daily'?r.accents[n%5]+r.details[n%3]:'';
    return r.prompt.replace('{主体}',()=>value?.trim()||subject(r))+extra;
  }
  function tab(name){
    mode=name; cat=''; query=''; filterType=''; $('q').value=''; limit=18; newest=true;
    render(); $('chips').scrollLeft=0;
  }
  function headings(){
    const nav=$('nav'); nav.replaceChildren();
    const links=[];
    if(rows.some(r=>r.kind==='source'))links.push(['source','作者图册']);
    if(rows.some(r=>r.kind==='source'&&!method(r)))links.push(['pick','今日选读']);
    if(rows.some(r=>r.kind==='studio'))links.push(['studio','图文库'],['daily','今日变体']);
    if(rows.some(r=>r.kind==='reference'))links.push(['reference','原帖索引']);
    links.push(['stars','我的收藏']);
    links.splice(1,0,['catalog','提示词分类']);
    for(const [k,v] of links){
      if(k==='catalog'){
        const link=el('a','nav-link',v);link.href='prompts.html';nav.append(link);continue;
      }
      const n=btn('',v+(k==='stars'?' '+rows.filter(r=>favorites.has(r.id)).length:''),()=>tab(k));
      pressed(n,k===mode);nav.append(n);
    }
    const local=rows.filter(r=>r.kind==='source');
    const tips=local.filter(method).length;
    const totals=keys(local.map(r=>r.url.split('/')[5])).length+' 篇话题 · '+(local.length-tips)+' 段提示词'+(tips?' · '+tips+' 条笔记':'')+' · '+keys(local.flatMap(r=>r.images)).length+' 张图片';
    const content={
      source:['SUNALL  /  LINUX DO','sunall 提示词图册',totals+(isLocal()?' · 18+ · 原帖整理':'')],
      studio:['PROMPT ATLAS  /  STUDIO','场景提示词','精选原创样片和完整提示词。拖入图册 ZIP 即可自动匹配，文件仅在当前浏览器读取。'],
      daily:['DAILY  /  '+day,'今日变体','按北京时间轮换主体、场景细节和质感。样片展示基础构图，复制时包含今天的变化。'],
      pick:['DAILY  /  '+day,'今日选读','每个场景从已收录的提示词中选一段。按北京时间轮换，不改变作者原文。'],
      reference:['INDEX  /  LINUX DO','sunall 原帖索引','以下为可公开核实的创作方法与原帖链接。限级图文请按论坛权限查看。'],
      stars:['SAVED  /  LOCAL','我的收藏','收藏标记只保存在当前浏览器。']
    }[mode];
    ['eyebrow','heading','intro'].forEach((s,i)=>$(s).textContent=content[i]);
    document.title=content[1]+' · 光册';
    $('stats').textContent=mode==='source'&&isLocal()?'仅供本地阅读 · 图文归原作者所有':'光册 · Prompt Atlas　/　非官方整理';


  }
  function starButton(b,r,large=false){
    const on=favorites.has(r.id);
    b.replaceChildren(icon('heart'),large?(on?'已收藏':'收藏'):'');
    b.setAttribute('aria-label',(on?'取消收藏 ':'收藏 ')+r.title);pressed(b,on);
    b.onclick=()=>{
      on?favorites.delete(r.id):favorites.add(r.id);
      let saved=true;
      try{localStorage.setItem('atlas:favorites',JSON.stringify([...favorites]))}catch{saved=false}
      if(!saved)say('浏览器限制存储，收藏只在本次有效');
      starButton(b,r,large);
      if(mode==='stars')render();
      else {
        headings();
        if(large)for(const x of document.querySelectorAll('.fav'))if(x.dataset.key===r.id)starButton(x,r);
      }
    };
  }
  function mask(text,shape='image'){
    const box=el('span','mask'); box.append(icon(shape),text);return box;
  }
  function pathFor(name){
    if(!files)return name;
    if(!files.has(name))return '';
    if(!urls.has(name))urls.set(name,URL.createObjectURL(files.get(name)));
    return urls.get(name);
  }
  function picture(r,index=0,large=false,allow=false){
    if(!allow&&isHidden(r)&&r.images.length)return mask('图片已隐藏','hide');
    const studio=r.kind==='studio';
    const src=studio?(r.sheet==='daily'?'art/daily.webp':'art/studio.webp'):r.images[index]?pathFor(r.images[index]):'';
    if(!src)return mask(r.images.length?'未找到配图':'仅原帖文字');
    const img=el('img',studio?'sheet tile'+r.tile:'');
    img.alt=r.title+(studio?' · 原创样片':' · 配图 '+(index+1));
    img.loading=large?'eager':'lazy';
    img.decoding='async';
    img.onerror=()=>img.replaceWith(mask('图片读取失败'));
    img.src=src;return img;
  }
  async function copy(r,b){
    const value=prompt(r,b===$('copy')?$('subject').value:undefined);
    try{
      await navigator.clipboard.writeText(value);
      say('已复制 '+value.length+' 字');
    } catch{
      if(!$('info').open)detail(r);
      const range=document.createRange();range.selectNodeContents($('content'));
      const s=window.getSelection();s.removeAllRanges();s.addRange(range);
      say('已选中全文，请使用系统复制');
    }
  }
  function card(r){
    const ref=r.kind==='reference', studio=r.kind==='studio';
    const article=el('article','card'+(ref?' ref':studio?'':' private'));
    article.id=r.id;
    const opener=btn('opener','',()=>detail(r));
    let reel;
    opener.setAttribute('aria-label','查看 '+r.title);
    if(!ref){
      const box=el('span','art');box.append(picture(r));
      if(!studio&&r.images.length>1&&!isHidden(r)){
        reel=el('div','miniReel');
        for(let t=1;t<Math.min(5,r.images.length);t++){
          const cell=btn('mini','',()=>detail(r,t));
          cell.setAttribute('aria-label','打开第 '+(t+1)+' 张配图');
          cell.append(picture(r,t));
          if(t===4&&r.images.length>5)cell.append(el('span','extraPics','+'+(r.images.length-5)));
          reel.append(cell);
        }
      }
      if(!studio)box.append(el('span','number',r.images.length?r.images.length+' 张':'仅文字'));
      if(isHidden(r)&&r.images.length)box.querySelector('.mask').lastChild.textContent='已隐藏 '+r.images.length+' 张配图';
      if(!box.parentNode)opener.append(box);
    }
    const name=el('span','cardName',mode==='daily'?subject(r):r.title);
    if(!reel)opener.append(name);
    if(ref)opener.append(el('span','excerpt',r.note));
    const star=el('button','fav');star.dataset.key=r.id;starButton(star,r);
    const end=el('div','cardEnd');
    end.append(el('span','',studio?r.category+'  ·  '+r.tags.slice(0,2).join(' / '):r.category+'  ·  '+(method(r)?'方法笔记':r.date)));
    if(ref) {
      const a=el('a','line','原帖');a.href=r.url;a.target='_blank';a.rel='noreferrer';a.append(icon('external'));end.append(a);
    }else end.append(btn('line','复制',e=>copy(r,e.currentTarget),'copy'));
    article.append(opener,star);
    if(reel)article.append(reel,name);
    if(!ref){
      const t=prompt(r);
      const prose=el('p','pairedText',t);
      article.append(prose);
      if(t.length>230){
        prose.classList.add('folded');
        const expand=btn('expand','展开全文',()=>{
          const folded=prose.classList.toggle('folded');
          expand.textContent=folded?'展开全文':'收起全文';
          expand.setAttribute('aria-expanded',String(!folded));
        });
        expand.setAttribute('aria-expanded','false'); article.append(expand);
      }
    }
    article.append(end);return article;
  }
  function render(){
    headings();
    topics();
    const grouped=byMode().filter(r=>mode!=='source'||!$('topic').value||$('topic').value===r.url.split('/')[5]);
    const toggle=$('byType');
    toggle.hidden=mode!=='source'||!grouped.some(method);
    toggle.replaceChildren();
    if(toggle.hidden)filterType='';
    else for(const [value,label] of [['','全部内容'],['prompt','提示词'],['note','方法笔记']]){
      const b=btn('line',label,()=>{filterType=value;cat='';limit=18;render()});
      pressed(b,filterType===value);toggle.append(b);
    }
    const data=grouped.filter(r=>!filterType||method(r)===(filterType==='note'));
    const cats=keys(data.map(r=>r.category));
    $('chips').replaceChildren();
    if(!cats.includes(cat))cat='';
    for(const c of ['',...cats]){
      const b=btn('chip',c||'全部',()=>{
        const x=$('chips').scrollLeft;cat=c;limit=18;render();
        $('chips').scrollLeft=x;
        const picked=$('chips').querySelector('[aria-pressed=true]');picked.focus({preventScroll:true});
        if($('chips').scrollWidth>$('chips').clientWidth)picked.scrollIntoView({block:'nearest',inline:'nearest'});
      });
      b.append(el('small','',c?data.filter(r=>r.category===c).length:data.length));pressed(b,c===cat);
      $('chips').append(b);
    }
    let result=data.filter(r=>(!cat||r.category===cat)&&query.split(/\s+/).every(part=>
      [r.title,r.category,r.author,r.note,r.url,prompt(r),...r.tags,...(r.kind==='studio'?[subject(r)]:[])].join(' ').toLowerCase().includes(part)));
    result.sort((a,b)=>(newest?1:-1)*b.date.localeCompare(a.date));
    $('count').textContent=result.length+' 条'+(query||cat?'匹配':'记录');
    $('safety').hidden=!isLocal()||!data.some(r=>r.kind==='source');
    $('safety').replaceChildren(icon(show?'hide':'eye'),show?'隐藏配图':'显示配图');
    $('sort').hidden=new Set(data.map(r=>r.date)).size<2;
    $('sort').replaceChildren(icon('sort'),newest?'最新优先':'最早优先');
    $('grid').replaceChildren(...result.slice(0,limit).map(card));
    $('paging').hidden=result.length<=limit;
    $('more').textContent='加载更多  ·  还有 '+(result.length-limit)+' 条';
    $('empty').hidden=!!result.length;
    const blank=!data.length&&mode==='stars';
    $('emptyTitle').textContent=blank?'还没有收藏':'没有匹配的记录';
    $('emptyNote').textContent=blank?'点击心形图标，把常用的提示词放在这里。':'试试更短的关键词，或切换到全部场景。';
    $('reset').textContent=blank?'浏览图册':'清除筛选';
    $('reset').onclick=()=>{$('topic').value='';tab(blank?(isLocal()?'source':'studio'):mode)};
  }


  function media(r,index,allow=false){
    activePic=index;
    $('stage').replaceChildren();$('strip').replaceChildren();
    $('media').hidden=!r.images.length&&r.kind!=='studio';
    if($('media').hidden)return;
    if(isHidden(r)&&!allow){
      const box=mask('本地成人内容 · 图片已隐藏','hide');
      box.append(btn('soft','仅显示这一组',()=>media(r,index,true)));
      $('stage').append(box);return;
    }
    const pic=picture(r,index,true,true);
    if(r.images.length&&pic.tagName==='IMG'){
      const link=el('a','full');
      link.href=pathFor(r.images[index]);link.target='_blank';link.rel='noreferrer';link.title='查看原图';link.append(pic);
      $('stage').append(link);
    }else $('stage').append(pic);
    if(r.images.length>1){
      for(const [side,step] of [['prev',-1],['next',1]]){
        const b=btn('turn '+side,'',()=>media(r,(index+step+r.images.length)%r.images.length,true),side);
        b.setAttribute('aria-label',step===1?'下一张':'上一张');
        $('stage').append(b);
      }
      $('stage').append(el('span','frameCount',(index+1)+' / '+r.images.length));
    }
    if(r.images.length>1)r.images.forEach((s,i)=>{
      const b=btn('thumb','',()=>media(r,i,true));
      b.setAttribute('aria-label','第 '+(i+1)+' 张');pressed(b,index===i);b.append(picture(r,i,false,true));$('strip').append(b);
    });
    requestAnimationFrame(()=>{$('strip').scrollLeft=Math.max(0,index*64-80)});
  }
  function detail(r,index=0){
    active=r;
    const f=$('info'), studio=r.kind==='studio', ref=r.kind==='reference';
    $('name').textContent=r.title;
    $('meta').textContent=studio?(mode==='daily'?'今日变体 · 原创样片':'原创模板 · 原创样片'):r.author+'  /  '+r.date;
    $('labels').replaceChildren(...keys([r.category,...r.tags]).map(v=>el('span','',v)));
    $('explain').textContent=r.note;
    $('source').hidden=!r.url;
    if(r.url)$('source').href=r.url;
    $('copy').hidden=$('promptTitle').hidden=$('content').hidden=ref;
    $('textLabel').textContent=method(r)?'方法笔记':'提示词';
    $('copyLabel').textContent=method(r)?'复制笔记':'复制提示词';
    $('change').hidden=!studio;
    $('subject').value=studio?subject(r):'';
    $('subject').oninput=()=>{
      const text=prompt(r,$('subject').value);
      $('content').textContent=text;
      $('length').textContent=text.length+' 字';
    };
    $('subject').oninput();
    $('copy').onclick=()=>copy(r,$('copy'));
    starButton($('favorite'),r,true);
    media(r,index);
    f.showModal();
    f.scrollTop=0; $('content').scrollTop=0;
    document.querySelector('.detail').scrollTop=0;
    f.querySelector('.close').focus({preventScroll:true});
    f.scrollTop=0;
  }
  document.querySelectorAll('dialog').forEach(d=>{
    d.querySelector('.close').onclick=()=>d.close();
    d.onclick=e=>{if(e.target===d){
      const a=d.getBoundingClientRect();
      if(e.clientX<a.left||e.clientY<a.top||e.clientX>a.right||e.clientY>a.bottom)d.close();
    }};
    d.onclose=()=>{
      if(d===$('info')){$('stage').replaceChildren();$('strip').replaceChildren();$('content').textContent='';active=null}
      $('toast').textContent='';
    };
  });
  $('q').oninput=()=>{query=$('q').value.trim().toLowerCase();limit=18;render()};
  $('topic').onchange=()=>{cat='';filterType='';limit=18;render()};
  $('sort').onclick=()=>{newest=!newest;limit=18;render()};
  $('safety').onclick=()=>{show=!show;render()};
  $('more').onclick=()=>{limit+=18;render()};
  let start;
  $('stage').addEventListener('touchstart',e=>{start=e.touches.length===1?e.touches[0]:null},{passive:true});
  $('stage').addEventListener('touchend',e=>{
    if(!start||!active||!$('strip').children.length)return;
    const dx=e.changedTouches[0].clientX-start.clientX,dy=e.changedTouches[0].clientY-start.clientY;
    start=null;
    if(Math.abs(dx)>50&&Math.abs(dx)>2*Math.abs(dy)){
      const n=active.images.length;
      media(active,(activePic+n+(dx<0?1:-1))%n,true);
    }
  },{passive:true});
  window.addEventListener('keydown',e=>{
    if(e.ctrlKey||e.metaKey||e.altKey||e.target.tagName==='INPUT')return;
    if(e.key==='/'&&!document.querySelector('dialog[open]')){e.preventDefault();$('q').focus()}
    if(!active||!$('strip').children.length||!['ArrowLeft','ArrowRight'].includes(e.key))return;
    e.preventDefault();
    const n=active.images.length;
    media(active,(activePic+n+(e.key==='ArrowRight'?1:-1))%n,true);
  });
  render();
  function jump(){
    const initial=rows.find(r=>'#'+r.id===location.hash);
    if(!initial)return;
    if(initial.kind!==mode)tab(initial.kind);
    limit=Math.max(18,byMode().indexOf(initial)+1);
    render();document.getElementById(initial.id)?.scrollIntoView({block:'center'});
    if(!$('info').open)detail(initial);
  }
  AtlasImport.start((items,mediaFiles)=>{
    if($('info').open)$('info').close();
    for(const url of urls.values())URL.revokeObjectURL(url);
    urls.clear();files=mediaFiles;
    rows=items;show=true;
    $('db').hidden=$('export').hidden=!!files;
    $('topic').replaceChildren();
    tab(isLocal()?'source':'studio');
    window.scrollTo(0,0);
  }).then(jump);
  function updateDay(){
    if(day===AtlasImport.today())return;
    day=AtlasImport.today();dayNo=Math.floor(Date.parse(day)/86400000);
    if(mode==='daily'||mode==='pick')render();
  }
  window.addEventListener('focus',updateDay);
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)updateDay()});
})();
