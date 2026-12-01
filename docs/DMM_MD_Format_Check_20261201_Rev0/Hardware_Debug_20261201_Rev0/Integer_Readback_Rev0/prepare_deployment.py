"""現在試行を閉じ、実機全37件と配置前manifestを照合して退避する。"""
import hashlib,json,time,shutil
from pathlib import Path
from mpremote.transport_serial import SerialTransport
out=Path(__file__).resolve().parent
m=json.loads((out/'Candidate_Manifest_Rev0.json').read_text(encoding='utf8'))
t=SerialTransport('COM14',timeout=2)
resume=False
def run(code):
 a,b=t.exec_raw(code,timeout=45)
 with (out/'predeploy_operations.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps({'code':code,'stdout':a.decode('utf8','replace'),'stderr':b.decode('utf8','replace')})+'\n')
 if b:raise RuntimeError(b.decode('utf8','replace'))
 return a.decode('utf8','replace')
def get(expr):
 s=run("print(chr(10)+'__JSON__'+json.dumps("+expr+")+'__END__')")
 return json.loads(s.rsplit('__JSON__',1)[1].split('__END__')[0])
try:
 for attempt in range(3):
  try:t.enter_raw_repl(soft_reset=False);break
  except Exception:
   if attempt==2:raise
   time.sleep(1)
 run("import sys,machine,binascii,json,hashlib\nassert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'\napp=getattr(sys.modules.get('src.main'),'active_app',None)\nassert app is not None\nassert not app._comm_busy()")
 resume=True
 prior=get("{'trial_id':app.logger.trial_id,'active':app.logger.active,'test_running':app.logger.test_running,'sd_status':app.logger.sd_status}")
 run("if app.logger.active or app.logger.test_running:\n assert app.execute_ate_line('TEST_END')=='OK'\napp.service_once()\nassert not app.logger.active and not app.logger.test_running\nassert app.logger.sd_sink.file is None\nassert not app.logger.queue\ndef digest(path):\n h=hashlib.sha256()\n with open(path,'rb') as f:\n  while True:\n   chunk=f.read(512)\n   if not chunk:break\n   h.update(chunk)\n return binascii.hexlify(h.digest()).decode()")
 hashes=get('{p:digest(p) for p in '+repr(list(m['before']))+'}')
 assert hashes==m['before'],'Device baseline changed'
 if not (out/'backup').exists():shutil.copytree(out/'payload',out/'backup')
 for path in m['targets']:
  data=t.fs_readfile(path)
  assert hashlib.sha256(data).hexdigest()==m['before'][path]
  (out/'backup'/path.lstrip('/')).write_bytes(data)
 for path,want in m['before'].items():
  assert hashlib.sha256((out/'backup'/path.lstrip('/')).read_bytes()).hexdigest()==want
 after=get("{'sd_status':app.logger.sd_status,'drop':app.logger.drop_count,'active':app.logger.active,'test_running':app.logger.test_running}")
 (out/'Predeployment_Rev0.json').write_text(json.dumps({'uid':m['uid'],'before_runtime':prior,'after_runtime':after,'hashes':hashes},indent=2),encoding='utf8')
 print('TRIAL_CLOSED; BASELINE_37_VERIFIED; BACKUP_37_VERIFIED',flush=True)
finally:
 if resume:t.exec_raw_no_follow('app.run()')
 t.close()
