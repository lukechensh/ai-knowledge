"""逐轮列出每个字段的得分和第一条输出，不调用模型。用法: trace.py codex"""
import json,sys,run
L={x['key']:x for l in open(run.HERE/'runs'/f'{sys.argv[1]}.jsonl') for x in [json.loads(l)] if x['ok']}
S={}
for k in L:
    if k.endswith('revise'): continue
    rows=run.TEST if k.endswith('test') else run.DEV
    S[k]=run.score(run.parse(L[k]['text'],'[',']'),rows)
for arm in ['history','latest']:
    print('\n##',arm)
    ks=['r0-dev']+[f'{arm}-r{i}-dev' for i in range(1,5)]+[f'{arm}-test']
    for f in run.FIELDS: print(f.ljust(9),run.DEV[0][1][f].ljust(9),' | '.join(f"{S[k][0][f][0]}({S[k][1][f]})" for k in ks if k in S))
    print('合计',[sum(S[k][1].values()) for k in ks if k in S])
