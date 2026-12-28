// Proves the source check rejects bad answers: one good answer must pass, each broken copy must fail for the expected reason.
import {check} from './source.mjs';
const text='[0:01:00] We moved the rule into a lint check\n[0:01:20] and the same mistake stopped coming back.\n[0:05:00] Last month I shipped 3,000 pull requests to production.';
const page='# Guide\nIntro text here.\n## Checks first\nPut the rule in a check, not in a prompt.';
const good=()=>({summary:'把规则写成自动检查，比反复在提示词里提醒更不容易重犯同样的错误。',limits:['只是作者自己的经验，没有对照组'],claims:[
  {claim:'把规则写成检查后，同样的错误不再出现',type:'效果',quote:'into a lint check and the same mistake stopped',at:'0:01:00',readerUse:'遇到重复错误时，先考虑写一条检查',verify:{do:'同一任务分两组，一组写提示词，一组用检查脚本',pass:'检查脚本组的违规数更少',fail:'两组违规数相同，或检查脚本组更多'}},
  {claim:'作者称上月合入 3000 个 PR',type:'自述数据',quote:'I shipped 3,000 pull requests to production',at:'0:05:00',readerUse:'只能当作规模参考，不能当作效果证据',verify:null}]});
const bad=[['找不到',a=>a.claims[0].quote='into a lint check and every mistake stopped'],['相差超过',a=>a.claims[0].at='0:04:00'],['应为 时',a=>a.claims[0].at='开头'],['不在引文里',a=>a.claims[1].claim='作者称上月合入 5000 个 PR'],
  ['type 只能是',a=>a.claims[0].type='结论'],['verify：应为对象',a=>a.claims[0].verify=null],['verify 应为 null',a=>a.claims[1].verify={}],['标准相同',a=>a.claims[0].verify.fail=a.claims[0].verify.pass],['readerUse',a=>a.claims[0].readerUse='有用'],
  ['引文与前面重复',a=>a.claims[1].quote=a.claims[0].quote],['1–5 条',a=>a.claims=Array(6).fill(a.claims[0])],['字段应为',a=>a.extra=1],['limits',a=>a.limits=[]],['summary',a=>a.summary='太短']];
const out=[];if(check(good(),text).length)out.push('正确的回答没有通过：'+check(good(),text));
for(const [want,edit] of bad){const a=good();edit(a);const e=check(a,text);if(!e.some(x=>x.includes(want)))out.push(`没有拦住「${want}」：${e}`)}
const p=good();p.claims=[{...p.claims[0],quote:'Put the rule in a check, not in a prompt.',at:'Checks first'}];if(check(p,page).length)out.push('文章类回答没有通过：'+check(p,page));p.claims[0].at='Missing';if(!check(p,page).some(x=>x.includes('小标题')))out.push('没有拦住错误的小标题');
if(out.length){console.error(out.join('\n'));process.exit(1)}console.log(`资料检查自测通过：正确回答 2 个，应拦住的错误 ${bad.length+1} 种`);
