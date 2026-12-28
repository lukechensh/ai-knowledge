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
// fenced blocks used by the content files
const blocks={
  // href | title | meta | claim | evidence | status
  entries:t=>`<ul class="entries">${rows(t).map(([h,ti,me,cl,ev,st])=>`<li><div class="who"><h3><a href="${h}">${ti}</a></h3><p>${me}</p></div><p class="claim">${cl}</p><div class="ev">${evidence(ev)}</div>${status(st)}</li>`).join('')}</ul>`,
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
  const at=body.indexOf('<h2'), intro=at<0?body:body.slice(0,at), parts=at<0?[]:body.slice(at).split(/(?=<h2)/), toc=[];
  body=intro+parts.map((s,i)=>s.replace(/^<h2(?: id="([^"]+)")?(?: data-status="([^"]+)")?>([\s\S]*?)<\/h2>/,(_,h,st,t)=>{h=h||'s'+(i+1);const y=t.match(meta.layout==='article'?/$^/:/^(.+?)(?:：| · )(.*)$/);toc.push([h,t]);return `<section id="${h}"><div class="side"><h2>${y?`<span class="year">${y[1]}</span> <span>${y[2]}</span>`:t}</h2>${st?status(st):''}</div><div class="sec">`})+'</div></section>').join('');
  const hasToc=meta.layout==='article';
  const links=nav.map(([p,t])=>`<a href="${root}${p==='index'?'':p+'.html'}"${p===id?' aria-current="page"':''}>${t}</a>`).join('');
  let side='';
  if(meta.layout==='home'){const st=[...body.matchAll(/class="status (\w+)"/g)].map(x=>x[1]);side=`<p class="tally"><b>${st.filter(x=>x!=='none').length}<span> / ${st.length}</span></b>条主张已做实验</p>`}
  const html=`<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${id==='index'?meta.title:meta.title+' · AI 验证笔记'}</title><meta name="description" content="${meta.desc}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Cpath d='M3 8.5l3.2 3.2L13 4.5' fill='none' stroke='%230b5d46' stroke-width='2.4'/%3E%3C/svg%3E">
<link rel="stylesheet" href="${root}style.css"></head>
<body><a class="skip" href="#main">跳到正文</a><header><a class="brand" href="${root}">AI 验证笔记</a><nav aria-label="主导航">${links}</nav></header>
<main id="main" class="${meta.layout}"><div class="head"><div><h1>${meta.title.replace(/^(.*?：)(.+)$/,'<span>$1</span><span>$2</span>')}</h1><p class="lede">${meta.desc}</p>${meta.status?`<p class="facts">${status(meta.status)}${meta.source?`<a href="${meta.source}">${meta.sourceLabel}</a>`:''}</p>`:''}</div>${side}</div>
${hasToc?`<div class="cols"><nav class="toc" aria-label="本页目录">${toc.map(([h,t])=>`<a href="#${h}">${t}</a>`).join('')}</nav><article>${body}</article></div>`:body}</main>
<footer>更新于 ${meta.updated||'2026-12-28'}。没有做过实验的内容一律标为「未验证」。</footer>${hasToc?`<script>
const links=[...document.querySelectorAll('.toc a')],secs=links.map(a=>document.getElementById(a.hash.slice(1)));
function mark(){let k=0;secs.forEach((s,i)=>{if(s.getBoundingClientRect().top<160)k=i});if(innerHeight+scrollY>=document.body.scrollHeight-4)k=secs.length-1;links.forEach((a,i)=>i===k?a.setAttribute('aria-current','true'):a.removeAttribute('aria-current'))}
addEventListener('scroll',mark,{passive:true});mark();</script>`:''}</body></html>`;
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
