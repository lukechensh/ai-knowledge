"""用法: run.py pilot|full|report codex|gemini ; run.py lock"""
import json,random,subprocess,sys,tempfile,hashlib,time,pathlib,threading
from concurrent.futures import ThreadPoolExecutor
HERE=pathlib.Path(__file__).parent; CALLS,TOKENS=20,dict(codex=400_000,gemini=850_000)
EXTRA={'codex':(1,15988)}  # 试跑时测固定开销的 1 次调用，计入上限
LOCK=threading.Lock()
FIELDS=['date','time','amount','member','contact','urgency','quantity','address','duration','invoice']
def data(seed,n=10):
    r=random.Random(seed); out=[]
    for i in range(n):
        items=r.sample(['苹果','梨','橙子','葡萄','香蕉','桃子'],r.choice([2,3])); q=[r.randint(2,9) for _ in items]
        f=dict(m=r.randint(1,12),d=r.randint(1,28),h=r.randint(1,8),half=r.random()<.5,amt=r.randint(11,99)*10,
          mem=(r.randint(1000,9999),r.randint(1000,9999)),sur=r.choice('王李张陈刘赵'),giv=r.choice(['小明','雨晴','建国','思远']),
          sex=r.choice(['先生','女士']),urg=r.choice([1,2,3]),items=items,q=q,
          dist=r.choice(['西湖区','滨江区','拱墅区','余杭区']),road=r.choice(['文三路','江南大道','莫干山路']),no=r.randint(2,99),
          dur=r.choice([(1,30),(2,0),(2,30),(0,30)]),inv=r.random()<.5)
        dur=(f"{f['dur'][0]}小时" if f['dur'][0] else '')+(f"{f['dur'][1]}分钟" if f['dur'][1] else '')
        text=(f"我是{f['sur']}{f['giv']}{f['sex']}，会员号VIP-{f['mem'][0]}-{f['mem'][1]}。2026年{f['m']}月{f['d']}日下午{f['h']}点{'半' if f['half'] else '整'}送到"
          f"杭州市{f['dist']}{f['road']}{f['no']}号，要"+'、'.join(f'{a}{b}箱' for a,b in zip(items,q))+f"，一共{f['amt']}元。卸货大约{dur}。"
          +{1:'不着急，晚点也行。',2:'请尽快安排。',3:'非常紧急，不能迟到！'}[f['urg']]+('需要发票。' if f['inv'] else '不用发票。'))
        out.append((text,gold(f)))
    return out
def gold(f):
    return dict(date=f"2026{f['m']:02}{f['d']:02}",time=f"{f['h']}:{'30' if f['half'] else '00'} PM",amount=str(f['amt']*100),
      member=str(f['mem'][1]),contact=f['sur']+f['sex'],urgency=str(f['urg']),quantity=str(len(f['items'])),address=f['dist'],
      duration={(1,30):'1.5',(2,0):'2',(2,30):'2.5',(0,30):'0.5'}[f['dur']],invoice='Y' if f['inv'] else 'N')
DEV,TEST=data(101),data(202)
SKILL0="# 订单留言抽取\n每条留言输出以下字段：\n- date：送货日期\n- time：送货时间\n- amount：金额\n- member：会员号\n- contact：联系人\n- urgency：紧急程度\n- quantity：数量\n- address：地址\n- duration：卸货时长\n- invoice：是否要发票"
def norm(v): return str(v).strip()
def exec_prompt(skill,rows):
    return f"严格按技能文档处理下面的留言。不要调用任何工具。只输出一个 JSON 数组，每条留言一个对象，含 id 和全部字段，不要解释。\n\n<技能>\n{skill}\n</技能>\n\n<留言>\n"+'\n'.join(f'{i+1}. {t}' for i,(t,_) in enumerate(rows))+"\n</留言>"
def rev_prompt(skill,rep,hist):
    p=f"""你负责改进一份信息抽取技能文档。不要调用任何工具。每个字段都有一条固定的写法约定，但没有人告诉你具体是什么，只能根据失败报告推测。
要求：
- 得满分的字段保持原规则；没得满分的字段，换成你认为最可能正确的写法，写明具体格式并举例。
- 同一字段的所有记录必须用同一条规则。
- 技能文档只写执行规则，不写修改记录、猜测或试过的做法。
只输出一个 JSON 对象：{{"diagnosis":"问题判断","changes":"逐字段写明从什么改成什么","skill":"完整的新技能文档"}}

<当前技能>
{skill}
</当前技能>

<本轮失败报告>
{rep}
</本轮失败报告>
"""
    if hist is not None: p+="\n<之前每轮的决策记录>\n"+('\n'.join(json.dumps(h,ensure_ascii=False) for h in hist) or '（这是第一轮，还没有记录）')+"\n</之前每轮的决策记录>\n"
    return p
def parse(s,o,c):
    return json.loads(s[s.index(o):s.rindex(c)+1],strict=False)
def score(ans,rows):
    by={int(a['id']):a for a in ans}; cols={f:[norm(by.get(i+1,{}).get(f,'缺失')) for i in range(len(rows))] for f in FIELDS}
    return cols,{f:sum(cols[f][i]==rows[i][1][f] for i in range(len(rows))) for f in FIELDS}
def report(cols,sc,rows):
    L=[]; ids={0,1,2}
    for f in FIELDS:
        L.append(f"{f}：{sc[f]}/{len(rows)} 正确")
        if sc[f]<len(rows):
            bad=[i for i in range(len(rows)) if cols[f][i]!=rows[i][1][f]][:3]
            ids|=set(bad); L+= [f"  错误例：留言 {i+1} 输出「{cols[f][i]}」" for i in bad]
    return '\n'.join(L)+"\n\n相关留言原文：\n"+'\n'.join(f'{i+1}. {t}' for i,(t,_) in enumerate(rows) if i in ids)
class Run:
    def __init__(s,m): s.m=m; s.p=HERE/'runs'/f'{m}.jsonl'; s.p.parent.mkdir(exist_ok=True); s.log=[json.loads(l) for l in s.p.open()] if s.p.exists() else []
    def used(s):
        a,b=EXTRA.get(s.m,(0,0)); return a+len(s.log),b+sum(x['tokens'] for x in s.log)
    def call(s,key,prompt,o,c):
        for x in s.log:
            if x['key']==key and x['ok']: assert x['prompt']==prompt,'提示词变了'; return parse(x['text'],o,c)
        n,t=s.used()
        if n>=CALLS or t>=TOKENS[s.m]: sys.exit(f'{s.m} 到上限: {n} 次 {t} token')
        t0=time.time(); text,use,tools=(codex if s.m=='codex' else gemini)(prompt)
        try: r=parse(text,o,c); ok=True
        except Exception: r=None; ok=False
        rec=dict(key=key,ok=ok,tokens=use['input']+use['output'],usage=use,tools=tools,sec=round(time.time()-t0,1),prompt=prompt,text=text)
        with LOCK:
            s.log.append(rec)
            with s.p.open('a') as fh: fh.write(json.dumps(rec,ensure_ascii=False)+'\n')
        print(s.m,key,ok,use,'工具',tools,rec['sec'],'秒',flush=True)
        return r if ok else s.call(key,prompt,o,c)
def codex(p):
    with tempfile.TemporaryDirectory() as d:
        r=subprocess.run(['codex','exec','--ignore-user-config','--ignore-rules','--ephemeral','--skip-git-repo-check','-s','read-only','-m','gpt-6.3-astra','--effort','low','--no-subagents','--no-read-memories','--web-search','disabled','--disable','shell_tool','--json','-C',d,'-'],input=p,capture_output=True,text=True,timeout=300)
    ev=[json.loads(l) for l in r.stdout.splitlines() if l.startswith('{')]
    items=[e['item'] for e in ev if e.get('type')=='item.completed']; u=[e['usage'] for e in ev if e.get('type')=='turn.completed']
    if not u: raise SystemExit('codex 失败: '+(r.stdout+r.stderr)[-1500:])
    u=u[-1]; return [i['text'] for i in items if i['type']=='agent_message'][-1],dict(input=u['input_tokens'],cached=u.get('cached_input_tokens',0),output=u['output_tokens']),[i['type'] for i in items if i['type'] not in('agent_message','reasoning')]
def gemini(p):
    with tempfile.TemporaryDirectory() as d:
        r=subprocess.run(['agy','--model','gemini-4-neon-low','--sandbox','--disable-slash-commands','--output-format','json','-p',p],cwd=d,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=170)
    (HERE/'runs'/'gemini-last.txt').write_text(r.stdout+'\n---\n'+r.stderr)
    j=json.loads(r.stdout); u=j['usage']
    return j.get('response') or j['result'],dict(input=u['input_tokens'],cached=u.get('cached_input_tokens',u.get('cache_read_input_tokens',0)),output=u['output_tokens']),[]
def main(mode,m):
    R=Run(m); a0=R.call('r0-dev',exec_prompt(SKILL0,DEV),'[',']'); c0,s0=score(a0,DEV); print('第0轮',sum(s0.values()),s0)
    def one(arm):
        skill,cols,sc=SKILL0,c0,s0; hist=[]; seen=[c0]; curve=[sum(s0.values())]; rep=0
        for k in range(1,2 if mode=='pilot' else 5):
            v=R.call(f'{arm}-r{k}-revise',rev_prompt(skill,report(cols,sc,DEV),hist if arm=='history' else None),'{','}')
            if mode=='pilot': print(v['diagnosis'][:300]); return
            before=sc; skill=v['skill']; a=R.call(f'{arm}-r{k}-dev',exec_prompt(skill,DEV),'[',']'); cols,sc=score(a,DEV)
            hist.append(dict(轮次=k,诊断=v['diagnosis'],修改=v['changes'],修改前得分=before,修改后得分=sc))
            rep+=sum(sc[f]<10 and any(cols[f]==o[f] for o in seen) for f in FIELDS); seen.append(cols); curve.append(sum(sc.values()))
        _,ts=score(R.call(f'{arm}-test',exec_prompt(skill,TEST),'[',']'),TEST)
        return dict(dev_curve=curve,test=sum(ts.values()),test_fields=ts,repeats=rep)
    if mode=='pilot': one('history'); n,t=R.used(); print('预计总用量',round(sum(x['tokens'] for x in R.log[:2])/2*19)); return
    with ThreadPoolExecutor(2) as ex: out=dict(zip(['history','latest'],ex.map(one,['history','latest'])))
    out['calls'],out['tokens']=R.used(); out['diff']=out['history']['test']-out['latest']['test']
    (HERE/'runs'/f'{m}-result.json').write_text(json.dumps(out,ensure_ascii=False,indent=1)); print(json.dumps(out,ensure_ascii=False,indent=1))
if __name__=='__main__':
    if sys.argv[1]=='lock':
        h=lambda b:hashlib.sha256(b).hexdigest()
        (HERE/'LOCK').write_text(f"answers {h(json.dumps([DEV,TEST],ensure_ascii=False).encode())}\nrun.py {h((HERE/'run.py').read_bytes())}\nPLAN.md {h((HERE/'PLAN.md').read_bytes())}\n")
    else: main(*sys.argv[1:3])
