// content/**/*.md -> docs/**/*.html (GitHub Pages serves docs/)
import fs from 'node:fs'; import path from 'node:path'; import {marked} from 'marked';
const src='content', out=process.env.OUT||'docs';
const NAV=['index','papers/skillhone','projects','people','milestones','method'], SITE='https://ai.hzchendou.com/';
// content/en/x.md is the English version of content/x.md; T is the language of the page being built
const LANG={
  zh:{code:'zh-CN',site:'AI 验证笔记',nav:['索引','论文','项目','人物','里程碑','验证方法'],skip:'跳到正文',mainNav:'主导航',toc:'本页目录',other:'EN',otherLabel:'Read this page in English',otherCode:'en',
    grades:['有对照','仅单项成绩','仅作者经验'],all:'全部',filterBy:'按证据强弱筛选',filter:'筛选：',card:'卡片：',sheet:'首页记录纸：',record:'记录 01',doubt:'疑点',ours:'我们的结论：',counts:['条主张','条有对照数据','条已做实验'],
    copy:'复制',copied:'已复制',manual:'已选中，请手动复制',home:/^(.*?)，(.+)$/,title:/^(.*?[：，])(.+)$/,
    foot:d=>`更新于 ${d}。没有做过实验的内容一律标为「未验证」。<br>本站用 <a href="https://www.goatcounter.com/help/privacy">GoatCounter</a> 统计访问和按钮点击。`},
  en:{code:'en',site:'AI Verification Notes',nav:['Index','Paper','Projects','People','Milestones','Method'],skip:'Skip to content',mainNav:'Main',toc:'On this page',other:'中文',otherLabel:'阅读中文版',otherCode:'zh-CN',
    grades:['With a control','Single score','Author experience'],all:'All',filterBy:'Filter by strength of evidence',filter:'Filter: ',card:'Card: ',sheet:'Home sheet: ',record:'Record 01',doubt:'Doubt',ours:'Our verdict: ',counts:['claims','with a control','tested by us'],
    copy:'Copy',copied:'Copied',manual:'Selected, copy it manually',home:/^(.*) (\S+ \S+)$/,title:/^(.*?[:,]) (.+)$/,
    foot:d=>`Updated ${d}. Anything we have not tested is marked “Not tested”.<br>This site uses <a href="https://www.goatcounter.com/help/privacy">GoatCounter</a> to count visits and button clicks.`},
};
let T=LANG.zh;
const STATUS={'未验证':'none','未复现':'fail','部分复现':'half','已复现':'full','Not tested':'none','Not reproduced':'fail','Partly reproduced':'half','Reproduced':'full'};
const status=s=>{if(!(s in STATUS))throw new Error('unknown status: '+s);return `<span class="status ${STATUS[s]}"><i aria-hidden="true"></i>${s}</span>`};
const rows=t=>t.trim().split('\n').map(l=>l.split('|').map(x=>x.trim()));
const bar=(label,v,main)=>{const n=Number(v);if(!(n>=0&&n<=100))throw new Error('bar value must be 0-100: '+v);return `<div class="bar${main?' main':''}"><span class="bl">${label}</span><span class="track" aria-hidden="true"><i style="width:${n}%"></i></span><span class="bv">${v}</span></div>`};
function evidence(s){
  const i=s.indexOf(':'),kind=s.slice(0,i),v=s.slice(i+1).trim();
  if(kind==='bars'){const [b,n]=v.split(' / ');return b.split(',').map((x,k)=>{const m=x.trim().match(/^(.*) ([\d.]+)$/);return bar(m[1],m[2],k===0)}).join('')+`<p class="note"><b>${T.grades[0]}</b>${n}</p>`}
  if(kind==='text'){const [g,a,b]=v.split(' / ');return `<p class="figure">${a}</p><p class="note"><b>${g}</b>${b}</p>`}
  if(kind==='none')return `<p class="absent">${v}</p>`;
  throw new Error('unknown evidence: '+s);
}
// fenced blocks used by the content files
const blocks={
  // href | title | meta | claim | evidence | status  (cards; evidence with a control group gets a wide card)
  entries:t=>{const rs=rows(t),grade=ev=>ev.startsWith('bars')?T.grades[0]:ev.startsWith('none')?T.grades[2]:ev.split(':')[1].split(' / ')[0].trim();
    const gs=T.grades,n=g=>rs.filter(r=>grade(r[4])===g).length;
    for(const r of rs)if(!gs.includes(grade(r[4])))throw new Error('unknown grade: '+grade(r[4]));
    const tabs=[[T.all,rs.length],...gs.map(g=>[g,n(g)])].map(([g,c],i)=>`<button type="button" data-g="${g}" data-goatcounter-click="filter/${g}" data-goatcounter-title="${T.filter}${g}" aria-pressed="${i===0}"><span>${g}</span><sup>${c}</sup></button>`).join('');
    return `<div class="tabs" role="group" aria-label="${T.filterBy}">${tabs}</div><ul class="cards">${rs.map(([h,ti,me,cl,ev,st],i)=>`<li class="${ev.startsWith('bars')?'wide':'half'} ${ev.startsWith('none')?'dark':''}" data-g="${grade(ev)}"><div class="ev">${evidence(ev)}</div><div class="txt"><p class="meta">${me}<span class="no" aria-hidden="true">${String(i+1).padStart(2,'0')}</span></p><h2><a href="${h}" data-goatcounter-click="card/${ti}" data-goatcounter-title="${T.card}${ti}">${ti}</a></h2><p class="claim">${cl}</p><p class="foot">${status(st)}</p></div></li>`).join('')}</ul>`},
  // hero record sheet, key: value lines (href, meta, title, claim with ==mark==, bars, doubt, status, source)
  sheet:t=>{const o=Object.fromEntries(t.trim().split('\n').map(l=>{const i=l.indexOf(':');return [l.slice(0,i).trim(),l.slice(i+1).trim()]}));
    return `<a class="stage" href="${o.href}" data-goatcounter-click="sheet/${o.title}" data-goatcounter-title="${T.sheet}${o.title}"><span class="sheet s1"></span><span class="sheet s2"></span><span class="sheet s3"><span class="sm"><span>${o.meta}</span><span>${T.record}</span></span><strong class="st">${o.title}</strong><span class="sc">${o.claim.replace(/==(.+?)==/g,'<mark>$1</mark>')}</span><span class="sb">${evidence('bars: '+o.bars+' / x').replace(/<p[\s\S]*$/,'').replace(/<(\/?)div/g,'<$1span')}</span><span class="sd"><b>${T.doubt}</b>${o.doubt}</span><span class="sv"><span>${T.ours}${o.status}</span><span>${o.source}</span></span></span></a>`},
  // first line: caption; then label | value | main?
  bars:t=>{const [c,...r]=t.trim().split('\n');return `<figure class="bars"><figcaption>${c}</figcaption>${r.map(l=>{const [a,b,m]=l.split('|').map(x=>x.trim());return bar(a,b,m==='main')}).join('')}</figure>`},
  // title | text
  steps:t=>`<ol class="steps">${rows(t).map(([a,b])=>`<li><strong>${a}</strong><span>${b}</span></li>`).join('')}</ol>`,
  // title | point ; point
  arms:t=>`<div class="arms">${rows(t).map(([a,b])=>`<div><h3>${a}</h3><ul>${b.split(';').map(x=>`<li>${x.trim()}</li>`).join('')}</ul></div>`).join('')}</div>`,
  // first line: title | expected cost or test status; the rest is copied verbatim
  prompt:t=>{const i=t.indexOf('\n'),[a,b]=t.slice(0,i).split('|').map(x=>x.trim()),esc=s=>s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
    return `<figure class="prompt"><figcaption><span><strong>${a}</strong>${b}</span><button type="button" data-goatcounter-click="copy/${a}" data-goatcounter-title="${T.copy}: ${a}">${T.copy}</button></figcaption><pre tabindex="0" aria-label="${a}">${esc(t.slice(i+1).trim())}</pre></figure>`},
};
marked.use({renderer:{code({text,lang}){return blocks[lang]?blocks[lang](text):false}}});
const files=fs.readdirSync(src,{recursive:true}).filter(f=>f.endsWith('.md')).sort();
const pages=files.map(f=>{
  const raw=fs.readFileSync(path.join(src,f),'utf8');
  const m=raw.match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/); if(!m) throw new Error('missing front matter: '+f);
  const meta=Object.fromEntries(m[1].split('\n').map(l=>{const i=l.indexOf(':');return [l.slice(0,i).trim(),l.slice(i+1).trim()]}));
  for(const k of ['title','desc','layout']) if(!meta[k]) throw new Error(`missing ${k}: ${f}`);
  const id=f.replace(/\.md$/,''), root='../'.repeat(id.split('/').length-1)||'./', en=id.startsWith('en/'), page=en?id.slice(3):id, base='../'.repeat(page.split('/').length-1)||'./';
  T=en?LANG.en:LANG.zh; const url=p=>p==='index'?'':p+'.html';
  let body=marked.parse(m[2]);
  // "**标签**：正文" paragraphs become label/content rows
  if(meta.layout==='fields') body=body.replace(/<p><strong>([^<（(]+?)(?: ?[（(]([^<）)]+)[）)])?<\/strong>[：:] ?([\s\S]*?)<\/p>/g,(_,k,s,v)=>`<div class="field"><p class="k">${k}${s?`<small>${s}</small>`:''}</p><p>${v}</p></div>`);
  body=body.replace(/<table>/g,'<div class="table"><table>').replace(/<\/table>/g,'</table></div>');
  const at=meta.layout==='home'?-1:body.indexOf('<h2'), intro=at<0?body:body.slice(0,at), parts=at<0?[]:body.slice(at).split(/(?=<h2)/), toc=[];
  body=intro+parts.map((s,i)=>s.replace(/^<h2(?: id="([^"]+)")?(?: data-status="([^"]+)")?>([\s\S]*?)<\/h2>/,(_,h,st,t)=>{h=h||'s'+(i+1);const y=t.match(meta.layout==='article'?/$^/:/^(.+?)(?:：|: | · )(.*)$/);toc.push([h,t]);return `<section id="${h}"><div class="side"><h2>${y?`<span class="year">${y[1]}</span> <span class="nm">${y[2]}</span>`:t}</h2>${st?status(st):''}</div><div class="sec">`})+'</div></section>').join('');
  const hasToc=meta.layout==='article';
  const links=NAV.map((p,i)=>[p,T.nav[i]]).map(([p,t])=>`<a href="${base}${url(p)}"${p===page?' aria-current="page"':''}>${t}</a>`).join('');
  let side='';
  let counts='';
  if(meta.layout==='home'){const st=[...body.matchAll(/class="status (\w+)"/g)].map(x=>x[1]),ctl=(body.match(/<li class="[^"]*" data-g="[^"]*"/g)||[]).filter(x=>x.endsWith(`data-g="${T.grades[0]}"`)).length;
    counts=`<ul class="counts"><li><b>${st.length}</b>${T.counts[0]}</li><li><b>${ctl}</b>${T.counts[1]}</li><li><b>${st.filter(x=>x!=='none').length}</b>${T.counts[2]}</li></ul>`;
    const m=body.match(/<a class="stage"[\s\S]*?<\/a>/); if(!m)throw new Error('home needs a sheet block'); side=m[0]; body=body.replace(m[0],'')}
  const html=`<!doctype html>
<html lang="${T.code}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${page==='index'?T.site:meta.title+' · '+T.site}</title><meta name="description" content="${meta.desc}">
${[["zh-CN",""],["en","en/"],["x-default",""]].map(([l,d])=>`<link rel="alternate" hreflang="${l}" href="${SITE}${d}${url(page)}">`).join("")}
<link rel="icon" type="image/png" href="${root}favicon.png">
<link rel="stylesheet" href="${root}style.css"></head>
<body><a class="skip" href="#main">${T.skip}</a><header><a class="brand" href="${base}"><img src="${root}logo.png" alt="" width="44" height="44">${T.site}</a><nav aria-label="${T.mainNav}">${links}</nav><a class="lang" href="${root}${en?url(page):"en/"+url(page)}" lang="${T.otherCode}" hreflang="${T.otherCode}" aria-label="${T.otherLabel}">${T.other}</a></header>
<main id="main" class="${meta.layout}"><div class="head"><div><h1>${meta.title.replace(meta.layout==='home'?T.home:T.title,'<span>$1</span> <span>$2</span>')}</h1><p class="lede">${meta.desc}</p>${counts}${meta.status?`<p class="facts">${status(meta.status)}${meta.source?`<a href="${meta.source}">${meta.sourceLabel}</a>`:''}</p>`:''}</div>${side}</div>
${hasToc?`<div class="cols"><nav class="toc" aria-label="${T.toc}">${toc.map(([h,t])=>`<a href="#${h}">${t}</a>`).join('')}</nav><article>${body}</article></div>`:body}</main>
<footer>${T.foot(meta.updated||'2026-12-28')}</footer>${hasToc?`<script>
const links=[...document.querySelectorAll('.toc a')],secs=links.map(a=>document.getElementById(a.hash.slice(1)));
let held=-1;function mark(){let k=0;secs.forEach((s,i)=>{if(s.getBoundingClientRect().top<160)k=i});if(innerHeight+scrollY>=document.body.scrollHeight-4)k=secs.length-1;if(held>=0)k=held;links.forEach((a,i)=>i===k?a.setAttribute('aria-current','true'):a.removeAttribute('aria-current'))}
links.forEach((a,i)=>a.addEventListener('click',()=>{held=i;mark()}));for(const e of ['wheel','touchmove','keydown','pointerdown'])addEventListener(e,()=>{held=-1},{passive:true});addEventListener('scroll',mark,{passive:true});mark();</script>`:''}${meta.layout==='home'?`<script>
const tabs=[...document.querySelectorAll('.tabs button')],cards=[...document.querySelectorAll('.cards>li')];
tabs.forEach(b=>b.addEventListener('click',()=>{const g=b.dataset.g,y=scrollY,ul=document.querySelector('.cards');ul.style.paddingBottom='';tabs.forEach(x=>x.setAttribute('aria-pressed',x===b));const on=cards.filter(c=>!(c.hidden=g!=='${T.all}'&&c.dataset.g!==g));cards.forEach(c=>c.classList.remove('solo'));document.querySelector('.cards').classList.toggle('even',g!=='${T.all}');if(on.length%2)on.at(-1).classList.add('solo');const gap=y+innerHeight-document.documentElement.scrollHeight;if(gap>0)ul.style.paddingBottom=gap+'px';scrollTo({top:y,behavior:'instant'})}));</script>`:''}
${body.includes('class="prompt"')?`<script>
document.querySelectorAll('.prompt button').forEach(b=>b.addEventListener('click',async()=>{const pre=b.closest('.prompt').querySelector('pre');let done=true;try{await navigator.clipboard.writeText(pre.textContent)}catch{getSelection().selectAllChildren(pre);done=false}b.textContent=done?'${T.copied}':'${T.manual}';setTimeout(()=>{b.textContent='${T.copy}'},2500)}));</script>`:''}
<script>document.querySelector('.lang').addEventListener('click',e=>{e.currentTarget.hash=location.hash})</script>
<script data-goatcounter="https://hzchendou.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script></body></html>`;
  return {id,html};
});
fs.rmSync(out,{recursive:true,force:true});
for(const {id,html} of pages){const d=path.join(out,id+'.html');fs.mkdirSync(path.dirname(d),{recursive:true});fs.writeFileSync(d,html)}
fs.copyFileSync('assets/style.css',out+'/style.css'); for(const f of ['logo.png','favicon.png'])fs.copyFileSync('assets/'+f,out+'/'+f); fs.cpSync('assets/fonts',out+'/fonts',{recursive:true});
// the display font is subset: every character on the site must be in it
const have=new Set(fs.readFileSync('assets/fonts/chars.txt','utf8')), all=[...new Set(pages.map(p=>p.html.replace(/<script>[\s\S]*?<\/script>/g,'')).join(''))].filter(c=>c>' ');
if(process.argv.includes('--chars')){fs.writeFileSync('assets/fonts/chars.txt',all.sort().join(''));console.log('chars',all.length)}
else{const miss=all.filter(c=>!have.has(c));if(miss.length){console.error('font misses: '+miss.join('')+'\nrun: npm run fonts');process.exit(1)}}
fs.rmSync(out+'/fonts/chars.txt',{force:true}); fs.writeFileSync(out+'/.nojekyll',''); fs.writeFileSync(out+'/CNAME','ai.hzchendou.com\n');
// fail on broken internal links and anchors
let bad=0;
for(const {id,html} of pages){const h=path.join(out,id+'.html');
  for(const [,u] of html.matchAll(/href="([^"]+)"/g)){ if(/^(https?:|data:)/.test(u))continue;
    const [p,a]=u.split('#'); let t=p?path.join(path.dirname(h),p):h; if(p.endsWith('/'))t=path.join(t,'index.html');
    if(!fs.existsSync(t)||(a&&!fs.readFileSync(t,'utf8').includes(`id="${a}"`))){console.error('broken link',h,u);bad++}}}
if(bad)process.exit(1); console.log('built',pages.length,'pages');
