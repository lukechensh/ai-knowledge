async page=>{const base='__BASE__',pages=__PAGES__,errs=[];let checked=0;const c=page.context();
await c.route(u=>!u.href.startsWith(base),r=>r.abort());
const jobs=pages.flatMap(p=>[[1440,900],[1024,768],[390,844],[320,700]].map(v=>[p,v]));
const one=async([p,[w,h]])=>{const q=await c.newPage(),at=`${p} @${w}px`;q.on('pageerror',e=>errs.push(['script-error',at,e.message]));
  await q.emulateMedia({reducedMotion:'reduce'});await q.setViewportSize({width:w,height:h});await q.goto(base+p);await q.evaluate(()=>document.fonts.ready);
  const r=await q.evaluate(async()=>{const out=[],D=document.documentElement,vw=innerWidth,seen=new Set(),add=(k,m)=>{if(!seen.has(k+m)){seen.add(k+m);out.push([k,m])}};
    scrollTo(300,0);if(scrollX)add('overflow',`页面可以横向滚动 ${Math.round(scrollX)}px`);scrollTo(0,0);
    const leaf=[...document.querySelectorAll('header *,main *,footer *')].filter(e=>!e.closest('.stage,.ev')&&[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()));
    const rects=e=>[...e.childNodes].filter(n=>n.nodeType===3&&n.textContent.trim()).flatMap(n=>{const g=document.createRange();g.selectNodeContents(n);return [...g.getClientRects()]}).filter(r=>r.width>2);
    const name=e=>e.textContent.trim().slice(0,12);
    for(const e of leaf){if(!e.closest('header nav'))for(const r of rects(e))if(r.right>vw+1||r.left<-1&&!e.closest('.skip')){add('overflow',`「${name(e)}」超出屏幕`);break}
      if(parseFloat(getComputedStyle(e).fontSize)<13.9&&e.tagName!=='CODE'&&!e.closest('code'))add('type-scale',`「${name(e)}」实际字号小于 14px`)}
    for(let y=0;y<D.scrollHeight;y+=Math.round(innerHeight/3)){scrollTo({top:y,behavior:'instant'});await new Promise(r=>requestAnimationFrame(r));
      const v=leaf.flatMap(e=>rects(e).filter(r=>r.bottom>0&&r.top<innerHeight).map(r=>[e,r]));
      for(let i=0;i<v.length;i++)for(let j=i+1;j<v.length;j++){const[a,A]=v[i],[b,B]=v[j];if(a===b||a.contains(b)||b.contains(a)||a.closest('h1')&&b.closest('h1'))continue;
        if(Math.min(A.right,B.right)-Math.max(A.left,B.left)>4&&Math.min(A.bottom,B.bottom)-Math.max(A.top,B.top)>9)add('text-overlap',`「${name(a)}」和「${name(b)}」重叠`)}}
    return out});
  for(const[k,m]of r)errs.push([k,at,m]);checked++;await q.close()};
await Promise.all(Array.from({length:6},async()=>{while(jobs.length)await one(jobs.shift())}));return {checked,errs}}
