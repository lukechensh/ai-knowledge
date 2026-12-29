// Style lint, rules are described in DESIGN.md. No dependencies beyond the build itself.
//   node scripts/lint.mjs            static checks: css, content, generated html
//   node scripts/lint.mjs --render   also open every page in a browser (needs playwright-cli)
import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os'; import http from 'node:http'; import {execFile,execFileSync} from 'node:child_process';
const errs=[], err=(rule,where,msg)=>{const e=`${rule}  ${where}  ${msg}`;if(!errs.includes(e))errs.push(e)};
const walk=(d,ext)=>fs.readdirSync(d,{recursive:true}).filter(f=>f.endsWith(ext)).map(f=>path.join(d,f)).sort();
const read=f=>fs.readFileSync(f,'utf8');

// ---------- css ----------
const CSS='assets/style.css', css=read(CSS).replace(/\/\*[\s\S]*?\*\//g,m=>m.replace(/[^\n]/g,' '));
const rules=[];
(function parse(from,to,at){let i=from,start=from;while(i<to){const c=css[i];
  if(c==='{'){const sel=css.slice(start,i).trim(),line=css.slice(0,i).split('\n').length;let d=1,j=i+1;while(j<to&&d){if(css[j]==='{')d++;if(css[j]==='}')d--;j++}
    if(/^@(media|keyframes|supports)/.test(sel))parse(i+1,j-1,[...at,sel]);
    else rules.push({sel,at,line,decls:css.slice(i+1,j-1).split(/;(?![^(]*\))/).map(x=>x.trim()).filter(Boolean).map(x=>{const k=x.indexOf(':');return [x.slice(0,k).trim(),x.slice(k+1).trim()]})});
    i=start=j}else i++}})(0,css.length,[]);
const SIZES=[14,14.5,15,15.5,16,16.5,17,18,19,20,22,23,24,28,31,32,33,34,36,38,40,42,44,68,80,92,116,124], RADII=['2px','4px','5px','24px','50%'], WIDTHS=['1180px','860px','375px'];
const vars=new Set(rules.filter(r=>r.sel===':root').flatMap(r=>r.decls.map(d=>d[0]))), used=new Set([...css.matchAll(/var\((--[\w-]+)/g)].map(m=>m[1]));
const NAMED=/(?<![\w-])(white|black|red|blue|green|yellow|orange|purple|pink|gray|grey|gold|brown|cyan|teal|navy|beige|ivory)(?![\w-])/i;
for(const v of used)if(!vars.has(v))err('css-variable',CSS,`${v} 没有在 :root 定义`);
for(const v of vars)if(!used.has(v))err('css-variable',CSS,`${v} 定义了但没有使用`);
for(const {sel,at,line,decls} of rules){const w=`${CSS}:${line} ${sel.slice(0,40)}`, root=sel===':root', face=sel==='@font-face';
  for(const [p,v] of decls){
    if(!root&&!face&&(/#[0-9a-f]{3,8}\b|\b(rgba?|hsla?|oklch|oklab|lab|lch|color-mix|color)\(/i.test(v)||/color|background|border|shadow|outline|fill|stroke/.test(p)&&NAMED.test(v.replace(/url\([^)]*\)/g,''))))err('color-token',w,`颜色要用 :root 里的变量，不要直接写「${v.slice(0,50)}」`);
    if(p==='font-family'&&!face&&!/^var\(--(body|dis)\)$/.test(v))err('font-family',w,'只能用 var(--body) 或 var(--dis)');
    if(p==='font'&&!/var\(--(body|dis)\)$|ui-monospace,Menlo,monospace$/.test(v))err('font-family',w,'只能用 var(--body)、var(--dis) 或代码字体');
    if(p==='font'||p==='font-size')for(const [m,n,u] of v.replace(/\/[\d.]+/g,'').matchAll(/([\d.]+)(px|rem|em|pt|vw)\b/g)){
      if(u==='px'?!SIZES.includes(+n)&&!/^min\(17\.4vw,104px\)$/.test(v):!(m==='.88em'||m==='17.4vw'))err('type-scale',w,`字号 ${m} 不在规范的字号表里`)}
    if(/^border(-\w+)*-radius$/.test(p)&&v.split(/[\s/]+/).some(x=>!RADII.includes(x)))err('radius',w,`圆角 ${v} 不在 ${RADII.join('、')} 里`);
    if(p==='box-shadow'&&!/^(none|var\(--(shade|ring-inv)\)|0 0 0 5px var\(--y\))$/.test(v))err('shadow',w,'阴影只能用 var(--shade)');
    if(/^(transition|animation)/.test(p)&&/\b(ease|ease-in|ease-out|ease-in-out|linear)\b(?!\))|cubic-bezier/.test(v.replace(/var\([^)]*\)/g,'')))err('easing',w,'缓动只能用 var(--ease)');
    if(/!important/.test(v)&&!at.some(a=>/reduced-motion:reduce/.test(a)))err('important',w,'不用 !important');
    if(p==='position'&&v==='sticky'&&!['.toc',':is(.fields,.timeline) .side'].includes(sel))err('sticky',w,'吸顶只允许用于目录和左栏标题');
  }
  for(const a of at)for(const [,x] of a.matchAll(/width:\s*([\d.]+\w+)/g))if(!WIDTHS.includes(x))err('breakpoint',w,`断点 ${x} 不在 ${WIDTHS.join('、')} 里`);
}

// ---------- content ----------
const LAYOUT=['home','article','fields','timeline'], BLOCK=['sheet','entries','bars','steps','arms','prompt'], STATUS=['未验证','未复现','部分复现','已复现'], LABEL=['主张','原理','证据','最小实验（待运行）','最小实验','来源'], EN_LABEL=['Claim','How it works','Evidence','Smallest test (not run yet)','Smallest test','Sources'], EN_STATUS=['Not tested','Not reproduced','Partly reproduced','Reproduced'];
const isEn=f=>f.startsWith(path.join('content','en')+path.sep);
for(const f of walk('content','.md')){const raw=read(f), m=raw.match(/^---\n([\s\S]*?)\n---\n/); if(!m){err('front-matter',f,'缺少开头的 front matter');continue}
  const meta=Object.fromEntries(m[1].split('\n').map(l=>{const i=l.indexOf(':');return [l.slice(0,i).trim(),l.slice(i+1).trim()]})), off=m[0].split('\n').length-1, L=raw.slice(m[0].length).split('\n');
  for(const k of ['title','desc','layout'])if(!meta[k])err('front-matter',f,`缺少 ${k}`);
  if(meta.layout&&!LAYOUT.includes(meta.layout))err('front-matter',f,`layout 只能是 ${LAYOUT.join('、')}`);
  const most=isEn(f)?140:60, okStatus=isEn(f)?EN_STATUS:STATUS, okLabel=isEn(f)?EN_LABEL:LABEL;
  if([...(meta.desc||'')].length>most)err('lede-length',f,`desc 有 ${[...meta.desc].length} 个字符，最多 ${most} 个`);
  if(meta.updated&&!/^\d{4}-\d\d-\d\d$/.test(meta.updated))err('front-matter',f,'updated 要写成 YYYY-MM-DD');
  if(meta.status&&!okStatus.includes(meta.status))err('status',f,`status 只能是 ${okStatus.join('、')}`);
  if(meta.status&&meta.status!==okStatus[0]&&!/\/experiments\/[\w-]+/.test(raw))err('status',f,'标为已做实验的页面必须链接到 experiments/ 里的原始记录');
  let block=null,quotes=0,inq=false;
  L.forEach((l,i)=>{const w=`${f}:${off+i+1}`, fence=l.match(/^```(.*)$/);
    if(fence){if(block===null){block=fence[1].trim();if(!BLOCK.includes(block))err('block',w,`代码块类型「${block}」没有样式，可用：${BLOCK.join('、')}`)}else block=null;return}
    const text=l.replace(/`[^`]*`/g,'').replace(/\]\([^)]*\)/g,']').replace(/https?:\S+/g,'');
    if(/\p{Script=Han}[,;:?!](?=\s|\p{Script=Han}|$)/u.test(text)&&!block&&!/^\|[\s:|-]+$/.test(l))err('punctuation',w,'中文后面用全角标点');
    if(/\p{Extended_Pictographic}/u.test(text))err('emoji',w,'不用 emoji');
    if(block==='bars'&&l.includes('|')){const n=+l.split('|')[1];if(!(n>=0&&n<=100))err('bars',w,'条形图的数值要在 0 到 100 之间')}
    if(block==='prompt'&&/^```prompt/.test(L[i-1])&&!/^[^|]+\|[^|]+$/.test(l))err('prompt',w,'提示词第一行写「标题 | 是否测试过和预计用量」');
    if(block)return;
    if(/^#{1,6}\s/.test(l)&&!/^## /.test(l))err('heading',w,'正文只用二级标题 ##');
    if(/!\[/.test(l))err('image',w,'规范里还没有图片样式，先补规范再用');
    if(/<\/?[a-z]/i.test(text)&&!/^<h2 id="[\w-]+"( data-status="[^"]+")?>[^<]+<\/h2>$/.test(l))err('raw-html',w,'不直接写 HTML（带 id 的 h2 除外）');
    const q=/^>/.test(l);if(q&&!inq)quotes++;inq=q;
    if(meta.layout==='timeline'&&/^\|/.test(l)&&!/^\|\s*(日期|Date|-)/.test(l)){const c=l.split('|').slice(1,-1).map(x=>x.trim());
      if(c.length!==3)err('timeline-row',w,'时间线每行三列：日期、事件、说明'); if(!/^\d\d-\d\d$/.test(c[0]))err('timeline-row',w,`日期「${c[0]}」要写成 MM-DD，跨天的写开始日期，范围放到说明里`)}
    if(meta.layout==='fields'){const k=l.match(/^\*\*([^*]+)\*\*[：:]/);if(k&&!okLabel.includes(k[1]))err('field-label',w,`「${k[1]}」不是规范里的栏目名`)}
  });
  if(quotes>1)err('callout',f,`黄色结论框有 ${quotes} 个，每页最多一个`);
}

// ---------- translations ----------
// every page exists in both languages with the same sections, links, statuses and numbers
const MONTH='January February March April May June July August September October November December'.split(' ');
const shape=(f,en)=>{const raw=read(f), m=raw.match(/^---\n([\s\S]*?)\n---\n/), head=m?m[1]:'', get=k=>(head.match(new RegExp(`^${k}: *(.*)$`,'m'))||[])[1]||'', all=en?EN_STATUS:STATUS;
  let body=raw.slice(m?m[0].length:0); const urls=[...body.matchAll(/\]\(([^)]+)\)/g)].map(x=>x[1]).sort(), ids=[...body.matchAll(/^<h2 id="([^"]+)"(?: data-status="([^"]+)")?/gm)].map(x=>x[1]+' '+all.indexOf(x[2]));
  body=(get('title')+'\n'+get('desc')+'\n'+get('sourceLabel')+'\n'+body).replace(/\]\([^)]+\)/g,']').replace(/https?:[^\s"<]+/g,'').replace(/(\d),(?=\d{3})/g,'$1');
  if(en)body=body.replace(new RegExp(`\\b(${MONTH.join('|')})\\b`,'g'),(x,_,i,all)=>x==='May'&&!/^ \d/.test(all.slice(i+3))?x:String(MONTH.indexOf(x)+1)).replace(/([\d.]+) million/g,(_,n)=>String(Math.round(n*1e6)));
  else body=body.replace(/([\d.]+) ?万/g,(_,n)=>String(Math.round(n*1e4)));
  return {'layout':get('layout'),'updated':get('updated'),'source':get('source'),'状态':all.indexOf(get('status')),'二级标题数量':(body.match(/^(## |<h2)/gm)||[]).length,'标题 id 和状态':ids.join(),'链接':urls.join('\n'),'组件':[...body.matchAll(/^```(\w+)/gm)].map(x=>x[1]).join(),'表格行数':(body.match(/^\|/gm)||[]).length,'数字':[...body.matchAll(/\d+(?:\.\d+)?/g)].map(x=>String(+x[0])).sort().join(' ')}};
const lost=(a,b)=>{const r=b.split(/[\n ]/);return a.split(/[\n ]/).filter(x=>{const i=r.indexOf(x);if(i<0)return true;r.splice(i,1);return false}).join(' ')};
for(const f of walk('content','.md')){const en=isEn(f), pair=en?path.join('content',path.relative(path.join('content','en'),f)):path.join('content','en',path.relative('content',f));
  if(!fs.existsSync(pair)){err('translation',f,`缺少对应的${en?'中文':'英文'}页面 ${pair}`);continue} if(en)continue;
  const a=shape(f,false), b=shape(pair,true);
  for(const k in a)if(a[k]!==b[k])err('translation',pair,`${k}与中文版不一致：中文多出「${lost(String(a[k]),String(b[k]))}」，英文多出「${lost(String(b[k]),String(a[k]))}」`);
  for(const l of read(pair).split('\n').filter(l=>/\p{Script=Han}/u.test(l.replace(/`[^`]*`/g,''))))err('translation',pair,`还有中文没翻译：${l.slice(0,40)}`);
}

// ---------- generated html ----------
const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'lint-')), fresh=path.join(tmp,'docs');
try{execFileSync('node',['scripts/build.mjs'],{env:{...process.env,OUT:fresh},stdio:'pipe'});
  const a=fs.readdirSync(fresh,{recursive:true}).sort(), b=fs.existsSync('docs')?fs.readdirSync('docs',{recursive:true}).sort():[];
  for(const f of new Set([...a,...b])){const x=path.join(fresh,f),y=path.join('docs',f);
    if(!fs.existsSync(x)||!fs.existsSync(y)||(fs.statSync(x).isFile()&&!fs.readFileSync(x).equals(fs.readFileSync(y))))err('build-stale',y,'和源文件不一致，先运行 npm run build')}
}catch(e){err('build','scripts/build.mjs',String(e.stderr||e.message).trim())}
const cssClass=new Set(rules.flatMap(r=>[...r.sel.replace(/\([^)]*"[^)]*\)/g,'').matchAll(/\.(-?[a-z_][\w-]*)/gi)].map(m=>m[1]))), pages=fs.existsSync(fresh)?walk(fresh,'.html'):[], all=pages.map(read).join('\n')+read('scripts/build.mjs');
for(const c of cssClass)if(!new RegExp(`(?<![\\w-])${c}(?![\\w-])`).test(all))err('css-unused',CSS,`.${c} 没有页面使用`);
for(const p of pages){const h=read(p).replace(/<script[\s\S]*?<\/script>/g,''), w=path.join('docs',path.relative(fresh,p));
  if((h.match(/<h1[ >]/g)||[]).length!==1)err('heading',w,'每页只有一个 h1');
  const ids=[...h.matchAll(/\sid="([^"]+)"/g)].map(m=>m[1]);for(const d of new Set(ids.filter((x,i)=>ids.indexOf(x)!==i)))err('duplicate-id',w,d);
  for(const [,s] of h.matchAll(/\sstyle="([^"]*)"/g))if(!/^width:[\d.]+%$/.test(s))err('inline-style',w,`不写行内样式「${s}」`);
  for(const [,c] of h.matchAll(/\sclass="([^"]*)"/g))for(const k of c.split(/\s+/).filter(Boolean))if(!cssClass.has(k)&&!['half','none','article','sec','bl'].includes(k))err('unknown-class',w,`.${k} 没有样式`);
}

// ---------- rendered pages ----------
if(process.argv.includes('--render')&&!errs.length){
  const srv=http.createServer((q,s)=>{let f=path.join(fresh,decodeURIComponent(new URL(q.url,'http://x').pathname));if(f.endsWith('/'))f+='index.html';
    fs.readFile(f,(e,d)=>{s.writeHead(e?404:200,{'content-type':{'.html':'text/html; charset=utf-8','.css':'text/css','.woff2':'font/woff2'}[path.extname(f)]||'text/plain'});s.end(d)})});
  await new Promise(r=>srv.listen(0,'127.0.0.1',r));
  const base=`http://127.0.0.1:${srv.address().port}/`, ses='lint'+process.pid, cli=(...a)=>new Promise((ok,no)=>execFile('playwright-cli',[`-s=${ses}`,...a],{cwd:tmp,maxBuffer:1e8,timeout:150000},(e,o,x)=>e?no(new Error(x||o||e.message)):ok(o)));
  try{await cli('open',base+'method.html'); fs.writeFileSync(path.join(tmp,'r.js'),read('scripts/lint-page.js').replace('__BASE__',base).replace('__PAGES__',JSON.stringify(pages.map(p=>path.relative(fresh,p)))));
    const o=await cli('--raw','run-code',read(path.join(tmp,'r.js')));let res;try{res=JSON.parse(o)}catch{throw new Error('浏览器检查没有返回结果：'+o.slice(0,400))}
    if(res.checked!==pages.length*4)err('render','docs',`只检查了 ${res.checked} 个画面，应为 ${pages.length*4} 个`);
    for(const [r,w,m] of res.errs)err(r,w,m); console.log(`浏览器检查 ${res.checked} 个画面`);
  }catch(e){err('render','playwright-cli',e.message.slice(0,500))}
  finally{await cli('close').catch(()=>{});srv.close()}
}
fs.rmSync(tmp,{recursive:true,force:true});
if(errs.length){console.error(errs.join('\n')+`\n\n样式检查不通过：${errs.length} 处。规则说明见 DESIGN.md`);process.exit(1)}
console.log(`样式检查通过：${rules.length} 条样式规则，${pages.length} 个页面${process.argv.includes('--render')?'，含浏览器检查':''}`);
