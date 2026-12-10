import json, time, sys, os, re, http.client, concurrent.futures as cf, threading
KEY = open(os.path.expanduser('~/.config/secrets/freellmapi.key')).read().strip()
OUT = '/var/mnt/storage/tmp-lab/llm-rank/runs'
lock = threading.Lock()

T1_CMD = "ls -la /tmp/lab_42 && echo done"
T1 = dict(
  messages=[{"role":"system","content":"You are a coding agent working in a Linux shell. Use the provided tools to act; do not just describe what you would do."},
            {"role":"user","content":f"Run exactly this shell command with the run tool, character for character, and nothing else: {T1_CMD}"}],
  tools=[{"type":"function","function":{"name":"run","description":"Run a shell command and return its output.","parameters":{"type":"object","properties":{"command":{"type":"string","description":"The shell command to run"}},"required":["command"]}}}],
  tool_choice="auto", max_tokens=4096)
T2 = dict(messages=[{"role":"user","content":"""Answer three digital-design questions. Be brief (1-3 sentences each) and start each answer with A1:, A2:, A3:.

Q1. In an ASM chart, state SHOW has two unconditional register transfers in its state box: DISPLAY <- MASK and MASK <- MASK shifted left by one (MASK(6 downto 0) & '0'). When the FSM enters SHOW, MASK = "00000100". After the single clock edge that leaves SHOW, what are the values of DISPLAY and MASK?

Q2. A VHDL testbench does `wait until rising_edge(clk);` and then immediately checks a signal q that the DUT's clocked process updates on that same edge (q <= d;). The check sees the OLD value of q. Why?

Q3. An FSM with 5 states uses one-flip-flop-per-state (one-hot) encoding. How many flip-flops does the state register need? How many would minimal binary encoding need?"""}], max_tokens=8192)
T3 = dict(messages=[{"role":"user","content":"""Write a synthesizable VHDL entity named shreg8 with exactly these ports:
  clk : in std_logic; rst : in std_logic; en : in std_logic; q : out std_logic_vector(7 downto 0)
Behaviour: 8-bit register. Synchronous active-high reset (on the rising edge of clk) loads "00000001"; reset has priority. Otherwise, on each rising edge of clk when en = '1', rotate the register left by one bit (bit 7 wraps around into bit 0). When en = '0' it holds. q always shows the register.
Use ieee.std_logic_1164 only. Reply with only the complete VHDL code (library clauses, entity and architecture) in a single ```vhdl code block."""}], max_tokens=8192)

QUOTA_PAT = re.compile(r'quota|rate.?limit|429|exhaust|too many requests|insufficient|credit', re.I)

def call(model, spec):
  body = dict(spec); body.update(model=model, stream=True, temperature=0, stream_options={"include_usage": True})
  t0 = time.time(); ttft=None; content=''; reasoning=''; tcalls={}; usage=None; served=None; err=None; status=None; hdrs={}
  try:
    c = http.client.HTTPConnection('127.0.0.1', 8082, timeout=240)
    c.request('POST','/v1/chat/completions', json.dumps(body), {'Authorization':'Bearer '+KEY,'Content-Type':'application/json'})
    r = c.getresponse(); status = r.status
    hdrs = {k.lower():v for k,v in r.getheaders() if k.lower().startswith(('x-','retry'))}
    if status != 200:
      err = f'HTTP {status}: ' + r.read().decode('utf8','replace')[:400]
    else:
      buf=b''
      for line in r:
        line=line.strip()
        if not line.startswith(b'data:'): continue
        data=line[5:].strip()
        if data==b'[DONE]': break
        try: j=json.loads(data)
        except Exception: continue
        if 'error' in j: err = 'STREAM ' + json.dumps(j['error'])[:400]; break
        served = j.get('model', served)
        if j.get('usage'): usage=j['usage']
        for ch in j.get('choices') or []:
          d = ch.get('delta') or {}
          got=False
          if d.get('content'): content += d['content']; got=True
          rc = d.get('reasoning_content') or d.get('reasoning')
          if rc: reasoning += rc; got=True
          for tc in d.get('tool_calls') or []:
            got=True
            i = tc.get('index',0); e = tcalls.setdefault(i, {'name':'','args':''})
            f = tc.get('function') or {}
            if f.get('name'): e['name'] += f['name']
            if f.get('arguments'): e['args'] += f['arguments']
          if got and ttft is None: ttft = time.time()-t0
  except Exception as e:
    err = 'EXC ' + repr(e)[:300]
  total = time.time()-t0
  ctoks = (usage or {}).get('completion_tokens')
  est = False
  if not ctoks and (content or reasoning or tcalls):
    ctoks = int((len(content)+len(reasoning)+sum(len(v['args']) for v in tcalls.values()))/4); est=True
  gen = total - (ttft or 0)
  tps = (ctoks/gen) if ctoks and gen>0.05 else None
  return dict(status=status, err=err, ttft=ttft, total=total, ctoks=ctoks, ctoks_est=est, tps=tps, served=served,
              content=content, reasoning_len=len(reasoning), tool_calls=list(tcalls.values()), usage=usage, hdrs=hdrs)

def is_quota(res):
  e = res.get('err') or ''
  return bool(e) and (res.get('status') in (429,402,503) or QUOTA_PAT.search(e))

def run_model(model):
  rec = {'model': model, 'tests': {}}
  only = os.environ.get('TESTS','T1,T2,T3').split(',')
  for name, spec in (('T1',T1),('T2',T2),('T3',T3)):
    if name not in only: continue
    res = call(model, spec); tries=1
    if res['err'] and not is_quota(res) and tries < 2:
      time.sleep(3); res2 = call(model, spec); res2['first_err']=res['err']; res=res2; tries=2
    res['tries']=tries
    rec['tests'][name]=res
    with lock: print(f"{model:32s} {name} status={res['status']} err={(res['err'] or '')[:90]!r} ttft={res['ttft']} total={res['total']:.1f} tps={res['tps']}", flush=True)
    if res['err'] and is_quota(res):
      rec['unavailable']=res['err']; break
  json.dump(rec, open(f"{OUT}/{model}{os.environ.get('SUFFIX','')}.json",'w'), indent=1)
  return rec

if __name__ == '__main__':
  models = sys.argv[1:]
  if os.environ.get('SUFFIX'):
    OUT_SUFFIX = os.environ['SUFFIX']
  with cf.ThreadPoolExecutor(int(os.environ.get('CONC','6'))) as ex:
    list(ex.map(run_model, models))
