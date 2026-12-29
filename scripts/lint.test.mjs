// Proves the lint can fail: each case breaks one rule in a throwaway copy and expects that rule to be reported.
import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os'; import {execFile} from 'node:child_process';
const css=(a,b)=>['assets/style.css',a,b], add=t=>['assets/style.css',/$/,t], md=(f,a,b)=>['content/'+f,a,b];
const P='papers/skillhone.md', M='milestones.md', CASES=[
  ['color-token',add('.lede{color:#123456}')],['color-token',add('.lede{color:rgb(1 2 3)}')],['color-token',add('.lede{color:red}')],
  ['css-variable',add('.lede{color:var(--nope)}')],['font-family',add('.lede{font-family:Arial}')],['type-scale',add('.lede{font-size:13px}')],['type-scale',add('.lede{font-size:1.2rem}')],
  ['radius',add('.lede{border-radius:12px}')],['shadow',add('.lede{box-shadow:0 1px 2px var(--k)}')],['easing',add('.lede{transition:color .2s ease-in}')],
  ['important',add('.lede{margin:0!important}')],['sticky',add('.lede{position:sticky}')],['breakpoint',add('@media(max-width:700px){.lede{margin:0}}')],['css-unused',add('.zzz{margin:0}')],
  ['lede-length',md(P,/^desc: .*$/m,'desc: '+'字'.repeat(61))],['front-matter',md(P,/^layout: .*$/m,'layout: wide')],['status',md(P,/\/experiments\/skillhone/,'/x')],
  ['heading',md(P,/^## 原理$/m,'### 原理')],['raw-html',md(P,/$/,'\n<div>x</div>\n')],['punctuation',md(P,/$/,'\n中文,标点\n')],['emoji',md(P,/$/,'\n完成 🎉\n')],
  ['image',md(P,/$/,'\n![图](a.png)\n')],['prompt',md(P,/$/,'\n```prompt\n没有写用量\n正文\n```\n')],['block',md(P,/$/,'\n```js\n1\n```\n')],['bars',md(P,/\| 70 \| main/,'| 170 | main')],['callout',md(P,/$/,'\n> 又一个\n')],
  ['timeline-row',md(M,/\| 03-12 \|/,'| 3月12日 |')],['field-label',md('projects.md',/\*\*主张\*\*/,'**观点**')],['inline-style',['scripts/build.mjs','<p class="lede">','<p class="lede" style="color:red">']],
  ['unknown-class',['scripts/build.mjs','<p class="lede">','<p class="lede big">']],['translation',md('en/papers/skillhone.md',/13\.4/,'14.3')],['translation',md('en/projects.md',/data-status="Not tested"/,'data-status="Reproduced"')],['translation',md('en/method.md',/300,000/,'30,000')],
  ['translation',md('en/method.md',/$/,'\n没有翻译的一句话。\n')],['translation',md('en/milestones.md',/2405\.15793/,'2405.15794')],['translation',md(P,/$/,'\n## 只加了中文\n\n新内容。\n')],['status',md('en/papers/skillhone.md',/^status: .*$/m,'status: 已复现')],
  ['build-stale',['docs/index.html','</main>',' </main>']],
];
const RENDER=[ // the sticky heading that covered the text on 2026-12-28, and a page wider than the phone
  ['text-overlap',css(':is(.fields,.timeline) .side{position:sticky','.side{position:sticky'),['scripts/lint.mjs',"':is(.fields,.timeline) .side'","'.side'"]],
  ['overflow',add('.lede{min-width:900px}')]];
const files=['assets','content','docs','scripts','package.json'];
const run=([rule,...edits],i,args=[])=>new Promise(ok=>{const d=fs.mkdtempSync(path.join(os.tmpdir(),'lt-'));for(const f of files)fs.cpSync(f,path.join(d,f),{recursive:true});fs.symlinkSync(path.resolve('node_modules'),path.join(d,'node_modules'));
  for(const [f,a,b] of edits){const p=path.join(d,f),s=fs.readFileSync(p,'utf8'),t=s.replace(a,()=>b);if(s===t)return ok(`无效用例 ${rule} #${i}：没有改动 ${f}`);fs.writeFileSync(p,t)}
  const go=()=>execFile('node',['scripts/lint.mjs',...args],{cwd:d},(e,o,x)=>{fs.rmSync(d,{recursive:true,force:true});ok(rule===null?(e?'干净的副本没有通过：\n'+x:null):e&&new RegExp(`^${rule}  `,'m').test(x)?null:`没有拦住 ${rule} #${i}\n${x.slice(0,300)}`)});
  rule==='build-stale'?go():execFile('node',['scripts/build.mjs'],{cwd:d},go)});
const pool=async(list,n,args)=>{const out=[],q=list.map((c,i)=>[c,i]);await Promise.all(Array.from({length:n},async()=>{while(q.length){const [c,i]=q.shift();out.push(await run(c,i,args))}}));return out};
const render=process.argv.includes('--render'), r=[...await pool([[null],...CASES],6),...(render?await pool(RENDER,2,['--render']):[])], bad=r.filter(Boolean);
if(bad.length){console.error(bad.join('\n'));process.exit(1)}
console.log(`lint 自测通过：干净副本 1 个，应拦住的改动 ${r.length-1} 个`);
