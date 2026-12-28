// Prepares a source for a free web AI, then checks the answer against the original text before it enters data/.
import fs from 'node:fs'; import path from 'node:path'; import {execFileSync} from 'node:child_process'; import {pathToFileURL} from 'node:url';
export const TYPES=['事实','技术做法','效果','自述数据','观点'], TESTABLE=['事实','技术做法','效果'];
const META=['title','url','author','date','kind','textFrom'], STAMP=/\[(\d+):(\d\d):(\d\d)\]/g;
const norm=s=>s.normalize('NFKC').toLowerCase().replace(STAMP,' ').replace(/[‘’]/g,"'").replace(/[“”]/g,'"').replace(/\s+/g,' ').trim();
const nums=s=>(s.normalize('NFKC').match(/\d[\d,.]*/g)||[]).map(n=>n.replace(/,/g,'').replace(/\.$/,''));
const secs=s=>{const m=/^(\d+):(\d\d):(\d\d)$/.exec(s);return m?+m[1]*3600+ +m[2]*60+ +m[3]:null};
// Every position (seconds) at which the quote starts; a quote can span timestamp lines.
function places(text,quote){const parts=text.split(/(?=\[\d+:\d\d:\d\d\])/),at=[];let all='';for(const p of parts){const m=/^\[(\d+:\d\d:\d\d)\]/.exec(p),n=norm(p);if(!n)continue;if(all)all+=' ';at.push([all.length,m?secs(m[1]):null]);all+=n}
  const q=norm(quote),out=[];for(let i=all.indexOf(q);i>=0;i=all.indexOf(q,i+1))out.push(at.filter(a=>a[0]<=i).pop()[1]);return out}
export function check(a,text){const e=[],str=(v,min,max,w)=>{if(typeof v!=='string'||[...v.trim()].length<min||[...v].length>max)e.push(`${w}：需要 ${min}–${max} 字`)};
  const keys=(o,want,w)=>{if(!o||typeof o!=='object'||Array.isArray(o)){e.push(`${w}：应为对象`);return false}const k=Object.keys(o).sort().join();if(k!==[...want].sort().join())e.push(`${w}：字段应为 ${want.join('、')}`);return true};
  if(!keys(a,['summary','claims','limits'],'顶层'))return e;
  str(a.summary,20,150,'summary');
  if(!Array.isArray(a.limits)||!a.limits.length||a.limits.length>3)e.push('limits：需要 1–3 条');else a.limits.forEach((l,i)=>str(l,5,80,`limits[${i}]`));
  if(!Array.isArray(a.claims)||!a.claims.length||a.claims.length>5){e.push('claims：需要 1–5 条');return e}
  const stamped=/\[\d+:\d\d:\d\d\]/.test(text), seen=new Set();
  a.claims.forEach((c,i)=>{const w=`观点 ${i+1}`;if(!keys(c,['claim','type','quote','at','readerUse','verify'],w))return;
    str(c.claim,8,80,w+' claim');str(c.quote,12,240,w+' quote');str(c.readerUse,10,80,w+' readerUse');if(!TYPES.includes(c.type))e.push(`${w}：type 只能是 ${TYPES.join('、')}`);
    if(typeof c.quote!=='string'||typeof c.claim!=='string'||typeof c.at!=='string')return;
    if(seen.has(norm(c.quote)))e.push(`${w}：引文与前面重复`);seen.add(norm(c.quote));
    const hit=places(text,c.quote);if(!hit.length)e.push(`${w}：引文在原文中找不到：「${c.quote.slice(0,60)}」`);
    else if(stamped){const t=secs(c.at);if(t===null)e.push(`${w}：at 应为 时:分:秒`);else if(!hit.some(h=>h!==null&&Math.abs(h-t)<=60))e.push(`${w}：位置与引文相差超过 60 秒`)}
    else if(!text.split('\n').some(l=>c.at.trim()&&norm(l.replace(/^#+\s*/,''))===norm(c.at)))e.push(`${w}：at 应为原文中的小标题`);
    const have=nums(c.quote),miss=nums(c.claim).filter(n=>!have.includes(n));if(miss.length)e.push(`${w}：数字 ${miss.join('、')} 不在引文里`);
    if(TESTABLE.includes(c.type)){if(keys(c.verify,['do','pass','fail'],w+' verify')){for(const k of ['do','pass','fail'])str(c.verify[k],8,160,`${w} verify.${k}`);if(c.verify.pass===c.verify.fail)e.push(`${w}：成立和不成立的标准相同`)}}
    else if(c.verify!==null)e.push(`${w}：${c.type} 的 verify 应为 null`)});
  return e}
const die=m=>{console.error(m);process.exit(1)};
function main(){const [cmd,id,...rest]=process.argv.slice(2);if(!['pack','check'].includes(cmd)||!/^[a-z0-9-]+$/.test(id||''))die('用法：npm run source -- pack <id>\n      npm run source -- check <id> --ai <名称> [--paste]');
  const dir=path.join('inbox',id),read=f=>{try{return fs.readFileSync(path.join(dir,f),'utf8')}catch{die(`缺少 ${path.join(dir,f)}`)}};
  const text=read('source.txt');let meta;try{meta=JSON.parse(read('meta.json'))}catch(x){die('meta.json 不是有效的 JSON：'+x.message)}
  const lack=META.filter(k=>!meta[k]);if(lack.length)die('meta.json 缺少 '+lack.join('、'));if(!['一手','二手'].includes(meta.kind))die('meta.json 的 kind 只能是 一手、二手');
  if(cmd==='pack'){const p=fs.readFileSync('prompts/extract.md','utf8').replace('{{TITLE}}',()=>meta.title).replace('{{TEXT}}',()=>text.trim());fs.writeFileSync(path.join(dir,'prompt.md'),p);
    let copied=false;try{execFileSync('pbcopy',{input:p,env:{...process.env,LANG:'en_US.UTF-8'}});copied=true}catch{}
    console.log(`已生成 ${dir}/prompt.md，共 ${[...p].length} 个字符${copied?'，已复制到剪贴板':''}`);return}
  const ai=rest[rest.indexOf('--ai')+1];if(!rest.includes('--ai')||!ai||ai.startsWith('--'))die('请用 --ai 写明网页版名称和模型');
  const raw=rest.includes('--paste')?execFileSync('pbpaste',{encoding:'utf8',env:{...process.env,LANG:'en_US.UTF-8'}}):read('answer.json');
  let a;try{a=JSON.parse(raw.slice(raw.indexOf('{'),raw.lastIndexOf('}')+1))}catch(x){die('回答不是有效的 JSON：'+x.message)}
  const e=check(a,text);if(e.length)die(`没有通过，${e.length} 处问题。把下面内容发回给同一个网页版 AI 修改：\n`+e.map(x=>'- '+x).join('\n'));
  const out=path.join('data/sources',id+'.json');if(fs.existsSync(out)&&JSON.parse(fs.readFileSync(out,'utf8')).review!=='待审核')die(`${out} 已审核过，不能覆盖`);
  const pick=Object.fromEntries(META.map(k=>[k,meta[k]]));
  fs.writeFileSync(out,JSON.stringify({id,...pick,review:'待审核',extractedBy:ai,summary:a.summary,claims:a.claims.map((c,i)=>({id:`c${i+1}`,...c,status:TESTABLE.includes(c.type)?'未验证':c.type==='观点'?'观点':'仅自述'})),limits:a.limits},null,2)+'\n');
  console.log(`通过：${a.claims.length} 条观点的引文都在原文中，已写入 ${out}，等待审核`)}
if(import.meta.url===pathToFileURL(process.argv[1]).href)main();
