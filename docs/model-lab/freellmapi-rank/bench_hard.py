import json, os, sys, re, subprocess, concurrent.futures as cf
BASE='/var/mnt/storage/tmp-lab/llm-rank'
ns={}; exec(open(f'{BASE}/scripts/bench.py').read().split("if __name__")[0], ns)
call=ns['call']; is_quota=ns['is_quota']
buggy=open(f'{BASE}/tb2/buggy/counter4.vhd').read()
err=open(f'{BASE}/tb2/buggy/err.txt').read()
tools=[{"type":"function","function":{"name":"run","description":"Run a shell command in the project directory and return its output.","parameters":{"type":"object","properties":{"command":{"type":"string"}},"required":["command"]}}},
       {"type":"function","function":{"name":"read_file","description":"Read a file and return its full contents.","parameters":{"type":"object","properties":{"path":{"type":"string"}},"required":["path"]}}},
       {"type":"function","function":{"name":"write_file","description":"Overwrite a file with the given full contents.","parameters":{"type":"object","properties":{"path":{"type":"string"},"content":{"type":"string"}},"required":["path","content"]}}}]
T4=dict(tools=tools, tool_choice="auto", max_tokens=8192, messages=[
 {"role":"system","content":"You are a coding agent in a Linux project directory. Act through the tools; do not ask the user questions."},
 {"role":"user","content":"counter4.vhd (a 4-bit up counter, synchronous active-high reset to 0, counts up by one per clock when en='1', wraps 15->0) fails to compile with GHDL. Fix it so it compiles with --std=08 and keeps exactly the same entity, ports and behaviour."},
 {"role":"assistant","content":None,"tool_calls":[{"id":"call_1","type":"function","function":{"name":"run","arguments":json.dumps({"command":"ghdl -a --std=08 counter4.vhd"})}}]},
 {"role":"tool","tool_call_id":"call_1","content":err},
 {"role":"assistant","content":None,"tool_calls":[{"id":"call_2","type":"function","function":{"name":"read_file","arguments":json.dumps({"path":"counter4.vhd"})}}]},
 {"role":"tool","tool_call_id":"call_2","content":buggy}])
T5=dict(max_tokens=8192, messages=[{"role":"user","content":"""Write a synthesizable VHDL Moore FSM named det1011 with exactly these ports:
  clk : in std_logic; rst : in std_logic; x : in std_logic; z : out std_logic
It detects the serial bit pattern 1011 on x (x is sampled on each rising edge of clk), with OVERLAPPING detections allowed (e.g. 1011011 contains two detections).
z must be '1' for exactly the clock cycle that follows the rising edge on which the final '1' of a 1011 pattern was sampled, and '0' otherwise; z depends only on the state (Moore).
rst is synchronous and active-high and returns the FSM to its initial state (no partial pattern remembered).
Use ieee.std_logic_1164 only. Reply with only the complete VHDL code in a single ```vhdl code block."""}])

def grade4(m, res):
  d=f'{BASE}/ghdl_hard/{m}/t4'; os.makedirs(d, exist_ok=True)
  w=[t for t in res['tool_calls'] if t['name']=='write_file']
  if not w: return 0, f"no write_file; calls={[t['name'] for t in res['tool_calls']]} text={res['content'][:80]!r}"
  try: a=json.loads(w[0]['args'])
  except Exception: return 0, 'bad json args'
  if os.path.basename(a.get('path','')) != 'counter4.vhd': return 0, 'path='+str(a.get('path'))
  open(f'{d}/counter4.vhd','w').write(a.get('content',''))
  r=subprocess.run([f'{BASE}/scripts/ghdl_check2.sh', d, 'counter4'],capture_output=True,text=True).stdout.strip()
  return (1 if r=='RESULT PASS' else 0), r
def grade5(m, res):
  d=f'{BASE}/ghdl_hard/{m}/t5'; os.makedirs(d, exist_ok=True)
  b=re.findall(r'```(?:vhdl|VHDL)?\s*\n(.*?)```', res['content'], re.S)
  open(f'{d}/det1011.vhd','w').write(max(b,key=len) if b else res['content'])
  r=subprocess.run([f'{BASE}/scripts/ghdl_check2.sh', d, 'det1011'],capture_output=True,text=True).stdout.strip()
  return (1 if r=='RESULT PASS' else 0), r
def run(m):
  rec={'model':m,'tests':{}}
  for name,spec,g in (('T4',T4,grade4),('T5',T5,grade5)):
    res=call(m, spec)
    if res['err']: res['score']=None; res['note']=res['err'][:200]
    else: res['score'], res['note'] = g(m, res)
    rec['tests'][name]=res
    print(f"{m:28s} {name} score={res['score']} total={res['total']:.1f} {res['note'][:120]}", flush=True)
    if res['err'] and is_quota(res): rec['unavailable']=res['err']; break
  json.dump(rec, open(f'{BASE}/runs-hard/{m}.json','w'), indent=1)
os.makedirs(f'{BASE}/runs-hard', exist_ok=True)
with cf.ThreadPoolExecutor(int(os.environ.get('CONC','4'))) as ex: list(ex.map(run, sys.argv[1:]))
print('HARD_DONE', flush=True)
