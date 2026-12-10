import json, glob, os, re, subprocess, statistics, sys
BASE='/var/mnt/storage/tmp-lab/llm-rank'
T1_CMD = "ls -la /tmp/lab_42 && echo done"
rows={}
for f in sorted(glob.glob(f'{BASE}/runs/*.json')):
  if f.endswith('.pass2.json'): continue
  r=json.load(open(f)); m=r['model']; t=dict(r['tests'])
  p2=f[:-5]+'.pass2.json'
  if os.path.exists(p2):
    r2=json.load(open(p2))
    for k,v in r2['tests'].items():
      if k not in t or t[k]['err'] or not v['err']: t[k]=dict(v, pass2=True)
    r['unavailable']=r2.get('unavailable')
  row={'model':m,'unavailable':r.get('unavailable')}
  # T1
  t1=t.get('T1')
  if t1 and not t1['err']:
    tc=t1['tool_calls']; ok=False; note=''
    if len(tc)==1 and tc[0]['name']=='run':
      try: ok = json.loads(tc[0]['args']).get('command')==T1_CMD
      except Exception: note='bad json'
      if not ok and not note: note='arg='+tc[0]['args'][:80]
    else: note=f"{len(tc)} calls; text={t1['content'][:80]!r}"
    row['T1']=int(ok); row['T1note']=note
  else: row['T1']=None; row['T1note']=(t1 or {}).get('err','not run')
  # T3
  t3=t.get('T3')
  if t3 and not t3['err']:
    blocks=re.findall(r'```(?:vhdl|VHDL)?\s*\n(.*?)```', t3['content'], re.S)
    code = max(blocks, key=len) if blocks else t3['content']
    d=f'{BASE}/ghdl/{m}'; os.makedirs(d, exist_ok=True)
    open(f'{d}/shreg8.vhd','w').write(code)
    res=subprocess.run([f'{BASE}/scripts/ghdl_check.sh', d],capture_output=True,text=True).stdout.strip()
    row['T3']=3 if res=='RESULT PASS' else 0; row['T3note']=res
  else: row['T3']=None; row['T3note']=(t3 or {}).get('err','not run')
  oks=[v for v in t.values() if not v['err']]
  row['median_total']=statistics.median([v['total'] for v in oks]) if oks else None
  row['median_ttft']=statistics.median([v['ttft'] for v in oks if v['ttft']]) if oks else None
  tp=[v['ctoks']/v['total'] for k,v in t.items() if not v['err'] and v.get('ctoks') and k!='T1']
  row['tps']=statistics.median(tp) if tp else None
  row['served']=sorted({(v['hdrs'].get('x-routed-via') or v.get('served') or '?') for v in oks})
  row['T2text']=(t.get('T2') or {}).get('content') if t.get('T2') and not t['T2']['err'] else (t.get('T2') or {}).get('err')
  rows[m]=row
json.dump(rows, open(f'{BASE}/auto_scores.json','w'), indent=1)
for m,r in rows.items():
  print(f"== {m} T1={r['T1']} ({r['T1note'][:100]}) T3={r['T3']} ({r['T3note'][:100]}) med={r['median_total']} tps={r['tps']} via={r['served']}")
