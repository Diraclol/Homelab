import json, glob, os, statistics
BASE='/var/mnt/storage/tmp-lab/llm-rank'
auto=json.load(open(f'{BASE}/auto_scores.json'))
wo={m['id']:m.get('context_length') for m in json.load(open(f'{BASE}/wo-models.json'))['data']}
T2={'qwen3.8-27b':3,'gpt-oss-120b':3,'gpt-oss-20b':3,'nemotron-3-ultra-550b':3,'nemotron-3-super-120b':3,'nemotron-3.5-lightning':3,
 'gemini-3-flash-preview':3,'gemini-3.5-flash':3,'gemini-3.6-flash':3,'gemini-3.7-flash':3,'glm-4.7-flash':3,'qwen-3.8-27b':3,
 'poolside-laguna-xs-2.1':2,'agnes-2.5-flash':2,'llama-4-scout':1,'mistral-small-3.1-24b':0}
rows=[]
for m,a in auto.items():
  # collect all request timings across passes
  reqs=[]
  for f in [f'{BASE}/runs/{m}.json', f'{BASE}/runs/{m}.pass2.json', f'{BASE}/runs-hard/{m}.json']:
    if os.path.exists(f):
      for k,v in json.load(open(f))['tests'].items():
        if not v['err']: reqs.append((k,v))
  hard={}
  if os.path.exists(f'{BASE}/runs-hard/{m}.json'):
    for k,v in json.load(open(f'{BASE}/runs-hard/{m}.json'))['tests'].items(): hard[k]=v.get('score')
  t2=T2.get(m)
  base=None if a['T1'] is None else (a['T1'] or 0)+(t2 or 0)+(a['T3'] or 0)
  q=None if base is None else base+sum(x or 0 for x in hard.values())
  med=statistics.median([v['total'] for k,v in reqs]) if reqs else None
  ttft=statistics.median([v['ttft'] for k,v in reqs if v['ttft']]) if reqs else None
  tps=[v['ctoks']/v['total'] for k,v in reqs if v.get('ctoks') and k not in ('T1',) and v['total']>0]
  rows.append(dict(model=m, ctx=wo.get('freellmapi/'+m), T1=a['T1'], T2=t2, T3=a['T3'], T4=hard.get('T4'), T5=hard.get('T5'),
    base=base, quality=q, med=med, ttft=ttft, tps=statistics.median(tps) if tps else None, n=len(reqs), via=a['served'],
    complete=(a['T1'] is not None and a['T3'] is not None and t2 is not None)))
rows.sort(key=lambda r:(-(r['quality'] if r['complete'] and r['quality'] is not None else -1), r['med'] or 1e9))
json.dump(rows, open(f'{BASE}/final.json','w'), indent=1)
f=lambda x,d=1: '-' if x is None else (f'{x:.{d}f}' if isinstance(x,float) else str(x))
for i,r in enumerate(rows,1):
  print(i, r['model'], r['ctx'], 'T1',f(r['T1']),'T2',f(r['T2']),'T3',f(r['T3']),'T4',f(r['T4']),'T5',f(r['T5']),'Q',f(r['quality']),'med',f(r['med']),'ttft',f(r['ttft']),'tps',f(r['tps'],0),'n',r['n'],r['via'])
