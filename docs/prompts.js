'use strict';
(()=>{
  const $=id=>document.getElementById(id);
  const el=(tag,cls='',text='')=>{
    const v=document.createElement(tag);v.className=cls;v.textContent=text;return v;
  };
  const data=window.ATLAS;
  if(!data||!Array.isArray(data.rows)){$('total').textContent='目录没有加载成功，请刷新页面。';return}
  let records=data.rows, imported=false,daily=new URLSearchParams(location.search).get('view')==='today', day=AtlasImport.today();
  const words=r=>r.kind==='studio'?r.prompt.replace('{主体}',r.subject):r.prompt;
  const isNote=r=>r.tags.includes('方法笔记');
  let timer;
  function say(s){
    clearTimeout(timer);$('toast').textContent=s;
    timer=setTimeout(()=>{$('toast').textContent=''},2200);
  }
  function copy(label,s){
    const b=el('button','soft',label);
    b.onclick=async()=>{
      try{await navigator.clipboard.writeText(s);say('已复制 '+s.length+' 字')}
      catch{
        const box=el('textarea','manual');box.value=s;box.readOnly=true;
        box.setAttribute('aria-label','手动复制');b.parentNode.after(box);box.focus();box.select();
        box.onblur=()=>box.remove();say('已选中，请使用系统复制');
      }
    };
    return b;
  }
  function go(){
    day=AtlasImport.today();
    const items=records.filter(r=>r.kind!=='reference'&&r.prompt);
    const rows=daily?AtlasImport.daily(items):items;
    $('clock').textContent=day+' · 北京时间';
    $('allNotes').setAttribute('aria-pressed',String(!daily));
    $('todayNotes').setAttribute('aria-pressed',String(daily));
    const part=$('words').value.trim().toLowerCase().split(/\s+/);
    const map=new Map();
    let count=0,notes=0;
    for(const r of rows){
      const content=[r.title,r.category,r.id,...r.tags,r.note,words(r)].join(' ').toLowerCase();
      if(!part.every(s=>content.includes(s)))continue;
      if(!map.has(r.category))map.set(r.category,[]);
      map.get(r.category).push(r);count++;if(isNote(r))notes++;
    }
    $('total').textContent=map.size+' 个分类 · '+(count-notes)+' 段提示词'+(notes?' · '+notes+' 条方法笔记':'')+((data.private||imported)?' · sunall':' · 项目原创');
    $('toc').replaceChildren();$('sections').replaceChildren();
    if(!map.size){
      const clear=el('button','solid','清除搜索');clear.onclick=()=>{$('words').value='';go()};
      $('sections').append(el('h2','','没有匹配的提示词'),clear);return;
    }
    for(const [name,items] of map){
      const id='group-'+name;
      const jump=el('a','jump',name);jump.href='#'+encodeURIComponent(id);
      jump.append(el('small','',items.length));$('toc').append(jump);
      const sec=el('section','group');sec.id=id;
      const head=el('div','groupHead');
      head.append(el('h2','',name),copy('复制本类 '+items.length+' 条',items.map(r=>r.title+'\n'+words(r)).join('\n\n')));
      sec.append(head);
      for(const r of items){
        const block=el('article','reading');block.id=r.id;
        const h=el('div','rowTitle');
        const title=el('h3','',r.title);
        const source=el('a','muted','看图文 ↗');
        source.href='index.html#'+encodeURIComponent(r.id);
        const text=words(r);
        h.append(title,source,copy('复制',text));
        block.append(h,el('div','metadata',r.tags.join('  /  ')+'　·　'+text.length+' 字'),el('p','readingBody',text));
        if(r.kind==='source'){
          const orig=el('a','muted',r.note+' 原帖 ↗');orig.href=r.url;orig.target='_blank';orig.rel='noreferrer';block.append(orig);
        }
        sec.append(block);
      }
      $('sections').append(sec);
    }
  }
  $('words').oninput=go;
  document.addEventListener('keydown',e=>{
    if(e.key==='/'&&e.target.tagName!=='INPUT'&&!e.ctrlKey&&!e.metaKey){
      e.preventDefault();$('words').focus()
    }
  });
  function changeView(value){
    daily=value;
    const url=new URL(location.href);url.hash='';
    if(daily)url.searchParams.set('view','today');else url.searchParams.delete('view');
    try{history.replaceState(null,'',url.href)}catch{}
    go();
  }
  $('allNotes').onclick=()=>changeView(false);
  $('todayNotes').onclick=()=>changeView(true);
  function updateDay(){if(day!==AtlasImport.today())go()}
  window.addEventListener('focus',updateDay);
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)updateDay()});
  go();
  AtlasImport.start((items,map)=>{records=items;imported=!!map;$('words').value='';go()}).then(()=>{
    try{document.getElementById(decodeURIComponent(location.hash.slice(1)))?.scrollIntoView()}catch{}
  });
})();
