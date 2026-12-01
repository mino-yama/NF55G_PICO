"""Snapshot the connected fixture before consolidating today's firmware."""
import json,hashlib
from pathlib import Path
from mpremote.transport_serial import SerialTransport
OUT=Path(__file__).resolve().parent
t=SerialTransport('COM14',timeout=2);app_seen=False
def execute(code):
 out,err=t.exec_raw(code,timeout=40)
 with (OUT/'operations.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps({'phase':'prepare','code':code,'stdout':out.decode('utf8','replace'),'stderr':err.decode('utf8','replace')},ensure_ascii=False)+'\n')
 if err:raise RuntimeError(err.decode('utf8','replace'))
 return out.decode()
def evaluate(expr):return json.loads(execute('print(json.dumps('+expr+'))').strip().splitlines()[-1])
try:
 t.enter_raw_repl(soft_reset=False)
 execute('''import sys,os,machine,binascii,json,hashlib
assert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'
app=getattr(sys.modules.get('src.main'),'active_app',None)
assert app is not None
assert not app._comm_busy()
''');app_seen=True
 before=evaluate("{'trial_id':app.logger.trial_id,'active':app.logger.active,'test_running':app.logger.test_running,'sd_status':app.logger.sd_status,'queue':app.logger.queue,'history':app.logger.test_history}")
 (OUT/'Logger_Before_Rev0.json').write_text(json.dumps(before,indent=2),encoding='utf8')
 if before['active'] or before['test_running']:
  assert evaluate("app.execute_ate_line('TEST_END')")=='OK'
 state=evaluate("{'active':app.logger.active,'test_running':app.logger.test_running,'sd_status':app.logger.sd_status,'queue_count':len(app.logger.queue),'drop_count':app.logger.drop_count,'history':app.logger.test_history}")
 assert not state['active'] and not state['test_running'] and not state['queue_count']
 paths=evaluate("['/src/'+n for n in os.listdir('/src') if n.endswith(('.py','.mpy')) and not os.stat('/src/'+n)[0]&0x4000]+['/main.py','/calibration_limits.py']")
 hashes={}
 for p in paths:
  b=t.fs_readfile(p);dest=OUT/'backup'/p.lstrip('/');dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
  hashes[p]=hashlib.sha256(b).hexdigest();print('BACKUP '+p,flush=True)
 (OUT/'Before_Manifest_Rev0.json').write_text(json.dumps({'uid':'2d35a1e11ac125e3','port':'COM14','hashes':hashes,'state':state},indent=2),encoding='utf8')
 print('BACKUP_COMPLETE',flush=True)
finally:
 if app_seen:t.exec_raw_no_follow('app.run()')
 t.close()
