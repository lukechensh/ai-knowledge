// content/**/*.md -> docs/**/*.html (GitHub Pages serves docs/)
import fs from 'node:fs'; import path from 'node:path'; import {marked} from 'marked';
const src='content', out=process.env.OUT||'docs';
const nav=[['index','索引'],['papers/skillhone','论文'],['projects','项目'],['people','人物'],['milestones','里程碑'],['method','验证方法']];
const STATUS={'未验证':'none','未复现':'fail','部分复现':'half','已复现':'full'};
const status=s=>{if(!(s in STATUS))throw new Error('unknown status: '+s);return `<span class="status ${STATUS[s]}"><i aria-hidden="true"></i>${s}</span>`};
const rows=t=>t.trim().split('\n').map(l=>l.split('|').map(x=>x.trim()));
const bar=(label,v,main)=>{const n=Number(v);if(!(n>=0&&n<=100))throw new Error('bar value must be 0-100: '+v);return `<div class="bar${main?' main':''}"><span class="bl">${label}</span><span class="track" aria-hidden="true"><i style="width:${n}%"></i></span><span class="bv">${v}</span></div>`};
function evidence(s){
  const i=s.indexOf(':'),kind=s.slice(0,i),v=s.slice(i+1).trim();
  if(kind==='bars'){const [b,n]=v.split(' / ');return b.split(',').map((x,k)=>{const m=x.trim().match(/^(.*) ([\d.]+)$/);return bar(m[1],m[2],k===0)}).join('')+`<p class="note"><b>有对照</b>${n}</p>`}
  if(kind==='text'){const [g,a,b]=v.split(' / ');return `<p class="figure">${a}</p><p class="note"><b>${g}</b>${b}</p>`}
  if(kind==='none')return `<p class="absent">${v}</p>`;
  throw new Error('unknown evidence: '+s);
}
// fenced blocks used by the content files
const blocks={
  // href | title | meta | claim | evidence | status  (cards; evidence with a control group gets a wide card)
  entries:t=>{const rs=rows(t),grade=ev=>ev.startsWith('bars')?'有对照':ev.startsWith('none')?'仅作者经验':ev.split(':')[1].split(' / ')[0].trim();
    const gs=['有对照','仅单项成绩','仅作者经验'],n=g=>rs.filter(r=>grade(r[4])===g).length;
    for(const r of rs)if(!gs.includes(grade(r[4])))throw new Error('unknown grade: '+grade(r[4]));
    const tabs=[['全部',rs.length],...gs.map(g=>[g,n(g)])].map(([g,c],i)=>`<button type="button" data-g="${g}" data-goatcounter-click="filter/${g}" data-goatcounter-title="筛选：${g}" aria-pressed="${i===0}"><span>${g}</span><sup>${c}</sup></button>`).join('');
    return `<div class="tabs" role="group" aria-label="按证据强弱筛选">${tabs}</div><ul class="cards">${rs.map(([h,ti,me,cl,ev,st],i)=>`<li class="${ev.startsWith('bars')?'wide':'half'} ${ev.startsWith('none')?'dark':''}" data-g="${grade(ev)}"><div class="ev">${evidence(ev)}</div><div class="txt"><p class="meta">${me}<span class="no" aria-hidden="true">${String(i+1).padStart(2,'0')}</span></p><h2><a href="${h}" data-goatcounter-click="card/${ti}" data-goatcounter-title="卡片：${ti}">${ti}</a></h2><p class="claim">${cl}</p><p class="foot">${status(st)}</p></div></li>`).join('')}</ul>`},
  // hero record sheet, key: value lines (href, meta, title, claim with ==mark==, bars, doubt, status, source)
  sheet:t=>{const o=Object.fromEntries(t.trim().split('\n').map(l=>{const i=l.indexOf(':');return [l.slice(0,i).trim(),l.slice(i+1).trim()]}));
    return `<a class="stage" href="${o.href}" data-goatcounter-click="sheet/${o.title}" data-goatcounter-title="首页记录纸：${o.title}"><span class="sheet s1"></span><span class="sheet s2"></span><span class="sheet s3"><span class="sm"><span>${o.meta}</span><span>记录 01</span></span><strong class="st">${o.title}</strong><span class="sc">${o.claim.replace(/==(.+?)==/g,'<mark>$1</mark>')}</span><span class="sb">${evidence('bars: '+o.bars+' / x').replace(/<p[\s\S]*$/,'').replace(/<(\/?)div/g,'<$1span')}</span><span class="sd"><b>疑点</b>${o.doubt}</span><span class="sv"><span>我们的结论：${o.status}</span><span>${o.source}</span></span></span></a>`},
  // first line: caption; then label | value | main?
  bars:t=>{const [c,...r]=t.trim().split('\n');return `<figure class="bars"><figcaption>${c}</figcaption>${r.map(l=>{const [a,b,m]=l.split('|').map(x=>x.trim());return bar(a,b,m==='main')}).join('')}</figure>`},
  // title | text
  steps:t=>`<ol class="steps">${rows(t).map(([a,b])=>`<li><strong>${a}</strong><span>${b}</span></li>`).join('')}</ol>`,
  // title | point ; point
  arms:t=>`<div class="arms">${rows(t).map(([a,b])=>`<div><h3>${a}</h3><ul>${b.split(';').map(x=>`<li>${x.trim()}</li>`).join('')}</ul></div>`).join('')}</div>`,
  // first line: title | expected cost or test status; the rest is copied verbatim
  prompt:t=>{const i=t.indexOf('\n'),[a,b]=t.slice(0,i).split('|').map(x=>x.trim()),esc=s=>s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
    return `<figure class="prompt"><figcaption><span><strong>${a}</strong>${b}</span><button type="button" data-goatcounter-click="copy/${a}" data-goatcounter-title="复制：${a}">复制</button></figcaption><pre tabindex="0" aria-label="${a}">${esc(t.slice(i+1).trim())}</pre></figure>`},
};
marked.use({renderer:{code({text,lang}){return blocks[lang]?blocks[lang](text):false}}});
const files=fs.readdirSync(src,{recursive:true}).filter(f=>f.endsWith('.md'));
const pages=files.map(f=>{
  const raw=fs.readFileSync(path.join(src,f),'utf8');
  const m=raw.match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/); if(!m) throw new Error('missing front matter: '+f);
  const meta=Object.fromEntries(m[1].split('\n').map(l=>{const i=l.indexOf(':');return [l.slice(0,i).trim(),l.slice(i+1).trim()]}));
  for(const k of ['title','desc','layout']) if(!meta[k]) throw new Error(`missing ${k}: ${f}`);
  const id=f.replace(/\.md$/,''), root='../'.repeat(id.split('/').length-1)||'./';
  let body=marked.parse(m[2]);
  // "**标签**：正文" paragraphs become label/content rows
  if(meta.layout==='fields') body=body.replace(/<p><strong>([^<（]+)(?:（([^<）]+)）)?<\/strong>：([\s\S]*?)<\/p>/g,(_,k,s,v)=>`<div class="field"><p class="k">${k}${s?`<small>${s}</small>`:''}</p><p>${v}</p></div>`);
  body=body.replace(/<table>/g,'<div class="table"><table>').replace(/<\/table>/g,'</table></div>');
  const at=meta.layout==='home'?-1:body.indexOf('<h2'), intro=at<0?body:body.slice(0,at), parts=at<0?[]:body.slice(at).split(/(?=<h2)/), toc=[];
  body=intro+parts.map((s,i)=>s.replace(/^<h2(?: id="([^"]+)")?(?: data-status="([^"]+)")?>([\s\S]*?)<\/h2>/,(_,h,st,t)=>{h=h||'s'+(i+1);const y=t.match(meta.layout==='article'?/$^/:/^(.+?)(?:：| · )(.*)$/);toc.push([h,t]);return `<section id="${h}"><div class="side"><h2>${y?`<span class="year">${y[1]}</span> <span class="nm">${y[2]}</span>`:t}</h2>${st?status(st):''}</div><div class="sec">`})+'</div></section>').join('');
  const hasToc=meta.layout==='article';
  const links=nav.map(([p,t])=>`<a href="${root}${p==='index'?'':p+'.html'}"${p===id?' aria-current="page"':''}>${t}</a>`).join('');
  let side='';
  let counts='';
  if(meta.layout==='home'){const st=[...body.matchAll(/class="status (\w+)"/g)].map(x=>x[1]),ctl=(body.match(/<li class="[^"]*" data-g="有对照"/g)||[]).length;
    counts=`<ul class="counts"><li><b>${st.length}</b>条主张</li><li><b>${ctl}</b>条有对照数据</li><li><b>${st.filter(x=>x!=='none').length}</b>条已做实验</li></ul>`;
    const m=body.match(/<a class="stage"[\s\S]*?<\/a>/); if(!m)throw new Error('home needs a sheet block'); side=m[0]; body=body.replace(m[0],'')}
  const html=`<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${id==='index'?'AI 验证笔记':meta.title+' · AI 验证笔记'}</title><meta name="description" content="${meta.desc}">
<link rel="icon" type="image/png" href="${root}favicon.png">
<link rel="stylesheet" href="${root}style.css"></head>
<body><a class="skip" href="#main">跳到正文</a><header><a class="brand" href="${root}"><img src="${root}logo.png" alt="" width="44" height="44">AI 验证笔记</a><nav aria-label="主导航">${links}</nav></header>
<main id="main" class="${meta.layout}"><div class="head"><div><h1>${meta.title.replace(meta.layout==='home'?/^(.*?)，(.+)$/:/^(.*?[：，])(.+)$/,'<span>$1</span> <span>$2</span>')}</h1><p class="lede">${meta.desc}</p>${counts}${meta.status?`<p class="facts">${status(meta.status)}${meta.source?`<a href="${meta.source}">${meta.sourceLabel}</a>`:''}</p>`:''}</div>${side}</div>
${hasToc?`<div class="cols"><nav class="toc" aria-label="本页目录">${toc.map(([h,t])=>`<a href="#${h}">${t}</a>`).join('')}</nav><article>${body}</article></div>`:body}</main>
<footer>更新于 ${meta.updated||'2026-12-28'}。没有做过实验的内容一律标为「未验证」。<br>本站用 <a href="https://www.goatcounter.com/help/privacy">GoatCounter</a> 统计访问和按钮点击。</footer>${hasToc?`<script>
const links=[...document.querySelectorAll('.toc a')],secs=links.map(a=>document.getElementById(a.hash.slice(1)));
let held=-1;function mark(){let k=0;secs.forEach((s,i)=>{if(s.getBoundingClientRect().top<160)k=i});if(innerHeight+scrollY>=document.body.scrollHeight-4)k=secs.length-1;if(held>=0)k=held;links.forEach((a,i)=>i===k?a.setAttribute('aria-current','true'):a.removeAttribute('aria-current'))}
links.forEach((a,i)=>a.addEventListener('click',()=>{held=i;mark()}));for(const e of ['wheel','touchmove','keydown','pointerdown'])addEventListener(e,()=>{held=-1},{passive:true});addEventListener('scroll',mark,{passive:true});mark();</script>`:''}${meta.layout==='home'?`<script>
const tabs=[...document.querySelectorAll('.tabs button')],cards=[...document.querySelectorAll('.cards>li')];
tabs.forEach(b=>b.addEventListener('click',()=>{const g=b.dataset.g,y=scrollY,ul=document.querySelector('.cards');ul.style.paddingBottom='';tabs.forEach(x=>x.setAttribute('aria-pressed',x===b));const on=cards.filter(c=>!(c.hidden=g!=='全部'&&c.dataset.g!==g));cards.forEach(c=>c.classList.remove('solo'));document.querySelector('.cards').classList.toggle('even',g!=='全部');if(on.length%2)on.at(-1).classList.add('solo');const gap=y+innerHeight-document.documentElement.scrollHeight;if(gap>0)ul.style.paddingBottom=gap+'px';scrollTo({top:y,behavior:'instant'})}));</script>`:''}
${body.includes('class="prompt"')?`<script>
document.querySelectorAll('.prompt button').forEach(b=>b.addEventListener('click',async()=>{const pre=b.closest('.prompt').querySelector('pre');let done=true;try{await navigator.clipboard.writeText(pre.textContent)}catch{getSelection().selectAllChildren(pre);done=false}b.textContent=done?'已复制':'已选中，请手动复制';setTimeout(()=>{b.textContent='复制'},2500)}));</script>`:''}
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
