// content/**/*.md -> docs/**/*.html (GitHub Pages serves docs/)
import fs from 'node:fs'; import path from 'node:path'; import {marked} from 'marked';
const src='content', out='docs';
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
// hand-drawn balance: claims on the left, finished experiments on the right; the tilt follows the real counts
function balance(done,total){
  const a=15*(1-done/total)*Math.PI/180,L=[240-155*Math.cos(a),84+155*Math.sin(a)],R=[240+155*Math.cos(a),84-155*Math.sin(a)],f=n=>n.toFixed(1);
  const pile=(n,cls)=>{let o='',k=0;for(const [row,c] of [[0,3],[1,2],[2,1]])for(let j=0;j<c&&k<n;j++,k++)o+=`<rect class="${cls}" x="${-17+(j-(c-1)/2)*37}" y="${88-row*27}" width="34" height="24" rx="4"/>`;return o};
  const pan=([x,y],inner,label,cls)=>`<g transform="translate(${f(x)} ${f(y)})"><g class="pan ${cls}"><path class="hl" d="M-60 121Q4 172 72 119Z"/><path d="M0 0L-66 114M0 0L66 114M-74 114H74M-66 114Q0 164 66 114"/>${inner}<text y="184">${label}</text></g></g>`;
  return `<svg class="balance" viewBox="0 0 480 420" role="img" aria-label="天平：左边 ${total} 条主张，右边 ${done} 个已完成的实验"><ellipse class="hl" cx="250" cy="396" rx="96" ry="13"/><path d="M240 84V384M168 388Q240 372 312 388M${f(L[0])} ${f(L[1])}Q240 74 ${f(R[0])} ${f(R[1])}"/><circle class="hl" cx="246" cy="66" r="17"/><circle cx="240" cy="62" r="17"/><path d="M232 62l6 6 11-12"/>${pan(L,pile(total,'blk'),total+' 条主张','l')}${pan(R,done?pile(done,'blk'):'<rect class="gap" x="-32" y="80" width="64" height="32" rx="6"/>',done+' 个实验','r')}</svg>`;
}
// fenced blocks used by the content files
const blocks={
  // href | title | meta | claim | evidence | status  (cards; evidence with a control group gets a wide card)
  entries:t=>{const rs=rows(t),grade=ev=>ev.startsWith('bars')?'有对照':ev.startsWith('none')?'仅作者经验':ev.split(':')[1].split(' / ')[0].trim();
    const gs=['有对照','仅单项成绩','仅作者经验'],n=g=>rs.filter(r=>grade(r[4])===g).length;
    for(const r of rs)if(!gs.includes(grade(r[4])))throw new Error('unknown grade: '+grade(r[4]));
    const tabs=[['全部',rs.length],...gs.map(g=>[g,n(g)])].map(([g,c],i)=>`<button type="button" data-g="${g}" aria-pressed="${i===0}"><span>${g}</span><sup>${c}</sup></button>`).join('');
    let w=0;return `<div class="tabs" role="group" aria-label="按证据强弱筛选">${tabs}</div><ul class="cards">${rs.map(([h,ti,me,cl,ev,st],i)=>`<li class="${ev.startsWith('bars')?(w++%2?'wide flip':'wide'):'half'}" data-g="${grade(ev)}"><div class="ev">${evidence(ev)}</div><div class="txt"><p class="meta">${me}<span class="no" aria-hidden="true">${String(i+1).padStart(2,'0')}</span></p><h2><a href="${h}">${ti}</a></h2><p class="claim">${cl}</p><p class="foot">${status(st)}<span class="go" aria-hidden="true">看原理和实验设计 →</span></p></div></li>`).join('')}</ul>`},
  // first line: caption; then label | value | main?
  bars:t=>{const [c,...r]=t.trim().split('\n');return `<figure class="bars"><figcaption>${c}</figcaption>${r.map(l=>{const [a,b,m]=l.split('|').map(x=>x.trim());return bar(a,b,m==='main')}).join('')}</figure>`},
  // title | text
  steps:t=>`<ol class="steps">${rows(t).map(([a,b])=>`<li><strong>${a}</strong><span>${b}</span></li>`).join('')}</ol>`,
  // title | point ; point
  arms:t=>`<div class="arms">${rows(t).map(([a,b])=>`<div><h3>${a}</h3><ul>${b.split(';').map(x=>`<li>${x.trim()}</li>`).join('')}</ul></div>`).join('')}</div>`,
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
  if(meta.layout==='home'){const st=[...body.matchAll(/class="status (\w+)"/g)].map(x=>x[1]);side=balance(st.filter(x=>x!=='none').length,st.length)}
  const html=`<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${id==='index'?'AI 验证笔记':meta.title+' · AI 验证笔记'}</title><meta name="description" content="${meta.desc}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Ccircle cx='8' cy='8' r='8' fill='%23ffe07a'/%3E%3Cpath d='M3 8.5l3.2 3.2L13 4.5' fill='none' stroke='%231a1a1a' stroke-width='2.4'/%3E%3C/svg%3E">
<link rel="stylesheet" href="${root}style.css"></head>
<body><a class="skip" href="#main">跳到正文</a><header><a class="brand" href="${root}">AI 验证笔记</a><nav aria-label="主导航">${links}</nav></header>
<main id="main" class="${meta.layout}"><div class="head"><div><h1>${meta.title.replace(/^(.*?[：，])(.+)$/,'<span>$1</span><span>$2</span>')}</h1><p class="lede">${meta.desc}</p>${meta.status?`<p class="facts">${status(meta.status)}${meta.source?`<a href="${meta.source}">${meta.sourceLabel}</a>`:''}</p>`:''}</div>${side}</div>
${hasToc?`<div class="cols"><nav class="toc" aria-label="本页目录">${toc.map(([h,t])=>`<a href="#${h}">${t}</a>`).join('')}</nav><article>${body}</article></div>`:body}</main>
<footer>更新于 ${meta.updated||'2026-12-28'}。没有做过实验的内容一律标为「未验证」。</footer>${hasToc?`<script>
const links=[...document.querySelectorAll('.toc a')],secs=links.map(a=>document.getElementById(a.hash.slice(1)));
function mark(){let k=0;secs.forEach((s,i)=>{if(s.getBoundingClientRect().top<160)k=i});if(innerHeight+scrollY>=document.body.scrollHeight-4)k=secs.length-1;links.forEach((a,i)=>i===k?a.setAttribute('aria-current','true'):a.removeAttribute('aria-current'))}
addEventListener('scroll',mark,{passive:true});mark();</script>`:''}${meta.layout==='home'?`<script>
const tabs=[...document.querySelectorAll('.tabs button')],cards=[...document.querySelectorAll('.cards>li')];
tabs.forEach(b=>b.addEventListener('click',()=>{const g=b.dataset.g;tabs.forEach(x=>x.setAttribute('aria-pressed',x===b));const half=[];cards.forEach(c=>{c.hidden=g!=='全部'&&c.dataset.g!==g;c.classList.remove('solo');if(!c.hidden&&c.classList.contains('half'))half.push(c)});if(half.length%2)half.at(-1).classList.add('solo')}));</script>`:''}</body></html>`;
  return {id,html};
});
fs.rmSync(out,{recursive:true,force:true});
for(const {id,html} of pages){const d=path.join(out,id+'.html');fs.mkdirSync(path.dirname(d),{recursive:true});fs.writeFileSync(d,html)}
fs.copyFileSync('assets/style.css',out+'/style.css'); fs.writeFileSync(out+'/.nojekyll','');
// fail on broken internal links and anchors
let bad=0;
for(const {id,html} of pages){const h=path.join(out,id+'.html');
  for(const [,u] of html.matchAll(/href="([^"]+)"/g)){ if(/^(https?:|data:)/.test(u))continue;
    const [p,a]=u.split('#'); let t=p?path.join(path.dirname(h),p):h; if(p.endsWith('/'))t=path.join(t,'index.html');
    if(!fs.existsSync(t)||(a&&!fs.readFileSync(t,'utf8').includes(`id="${a}"`))){console.error('broken link',h,u);bad++}}}
if(bad)process.exit(1); console.log('built',pages.length,'pages');
