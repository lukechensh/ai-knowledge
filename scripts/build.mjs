// content/**/*.md -> docs/**/*.html (GitHub Pages serves docs/)
import fs from 'node:fs'; import path from 'node:path'; import {marked} from 'marked';
const src='content', out='docs';
const nav=[['index','索引'],['papers/skillhone','论文'],['projects','项目'],['people','人物'],['milestones','里程碑'],['method','验证方法']];
const files=fs.readdirSync(src,{recursive:true}).filter(f=>f.endsWith('.md'));
fs.rmSync(out,{recursive:true,force:true}); fs.mkdirSync(out,{recursive:true});
for(const f of files){
  const raw=fs.readFileSync(path.join(src,f),'utf8');
  const m=raw.match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/); if(!m) throw new Error('missing front matter: '+f);
  const meta=Object.fromEntries(m[1].split('\n').map(l=>{const i=l.indexOf(':');return [l.slice(0,i).trim(),l.slice(i+1).trim()]}));
  for(const k of ['title','desc']) if(!meta[k]) throw new Error(`missing ${k}: ${f}`);
  const id=f.replace(/\.md$/,''), root='../'.repeat(id.split('/').length-1)||'./';
  const links=nav.map(([p,t])=>`<a href="${root}${p==='index'?'':p+'.html'}"${p===id?' aria-current="page"':''}>${t}</a>`).join('');
  const body=marked.parse(m[2]).replace(/<table>/g,'<div class="table" tabindex="0"><table>').replace(/<\/table>/g,'</table></div>');
  const html=`<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${id==='index'?meta.title:meta.title+' · AI 验证笔记'}</title><meta name="description" content="${meta.desc}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Cpath d='M3 8.5l3.2 3.2L13 4.5' fill='none' stroke='%230b5d46' stroke-width='2.4'/%3E%3C/svg%3E">
<link rel="stylesheet" href="${root}style.css"></head>
<body><a class="skip" href="#main">跳到正文</a><header><a class="brand" href="${root}">AI 验证笔记</a><nav aria-label="主导航">${links}</nav></header>
<main id="main" class="${id==='index'?'home':'article'}"><h1>${meta.title}</h1><p class="lede">${meta.desc}</p>
${body}</main><footer>更新于 ${meta.updated||'2026-12-28'} · 未经实验的内容一律标为「未验证」</footer></body></html>`;
  const dest=path.join(out,id+'.html'); fs.mkdirSync(path.dirname(dest),{recursive:true}); fs.writeFileSync(dest,html);
}
fs.copyFileSync('assets/style.css',out+'/style.css'); fs.writeFileSync(out+'/.nojekyll','');
// fail on broken internal links
let bad=0; for(const f of files){const h=path.join(out,f.replace(/\.md$/,'.html'));for(const [,u] of fs.readFileSync(h,'utf8').matchAll(/href="([^"#][^"]*)"/g)){if(/^(https?:|data:)/.test(u))continue;let t=path.join(path.dirname(h),u.split('#')[0]);if(u.endsWith('/'))t=path.join(t,'index.html');if(!fs.existsSync(t)){console.error('broken link',h,u);bad++}}}
if(bad)process.exit(1); console.log('built',files.length,'pages');
