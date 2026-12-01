"""承認済みAR整数返却を1ファイル再配置する。製品へのAD/AR送信は行わない。"""
import json,hashlib,time
from pathlib import Path
from mpremote.transport_serial import SerialTransport
out=Path(__file__).resolve().parent
root=out.parents[3]
data=(root/'src/calibration_write.py').read_bytes()
sha=lambda value:hashlib.sha256(value).hexdigest()
target='/src/calibration_write.py'
stage='/_ar_integer_confirm_20261201_rev1.stage'
backup='/_ar_integer_before_confirm_20261201_rev1.py'
assert not (out/'Applied_Rev1.json').exists()
(out/'payload').mkdir(exist_ok=True)
(out/'payload/calibration_write.py').write_bytes(data)
t=SerialTransport('COM14',timeout=2)
resume=False
result={'status':'PREPARING','port':'COM14','uid':'2d35a1e11ac125e3',
        'product_ad_ar_sent':False,'latest_approved':False,'monitor_restarted':False}
def run(code):
 a,b=t.exec_raw(code,timeout=45)
 with (out/'operations.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps({'code':code,'stdout':a.decode('utf8','replace'),'stderr':b.decode('utf8','replace')})+'\n')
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
 run("import sys,machine,binascii,json,os,hashlib\nassert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'\napp=getattr(sys.modules.get('src.main'),'active_app',None)\nassert app is not None\nassert not app._comm_busy()")
 resume=True
 result['before_runtime']=get("{'trial':app.logger.trial_id,'active':app.logger.active,'test_running':app.logger.test_running,'sd_status':app.logger.sd_status}")
 run("if app.logger.active or app.logger.test_running:\n assert app.execute_ate_line('TEST_END')=='OK'\napp.service_once()\nassert not app.logger.active and not app.logger.test_running\nassert not app.logger.queue\nassert app.logger.sd_sink.file is None\ndef digest(path):\n h=hashlib.sha256()\n with open(path,'rb') as f:\n  while True:\n   chunk=f.read(512)\n   if not chunk:break\n   h.update(chunk)\n return binascii.hexlify(h.digest()).decode()\ndef exists(path):\n try:os.stat(path);return True\n except OSError as err:\n  if err.args[0]==2:return False\n  raise\npaths=['/src/'+name for name in os.listdir('/src') if name.endswith('.py')]\npaths+=['/'+name for name in ('main.py','calibration_limits.py','manufacturing_parameters.py') if exists('/'+name)]")
 result['before_files']=get('{path:digest(path) for path in paths}')
 before=t.fs_readfile(target)
 (out/'before_calibration_write.py').write_bytes(before)
 assert sha(before)==result['before_files'][target]
 result['expected_files']=result['before_files'].copy()
 result['expected_files'][target]=sha(data)
 (out/'Preparation_Rev1.json').write_text(json.dumps(result,indent=2),encoding='utf8')
 # ログを閉じてからsoft resetし、compile用のRAMを確保する。
 t.enter_raw_repl(soft_reset=True)
 resume=False
 run("import os,machine,binascii,hashlib\nassert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'\ndef digest(path):\n h=hashlib.sha256()\n with open(path,'rb') as f:\n  while True:\n   chunk=f.read(512)\n   if not chunk:break\n   h.update(chunk)\n return binascii.hexlify(h.digest()).decode()\ndef exists(path):\n try:os.stat(path);return True\n except OSError as err:\n  if err.args[0]==2:return False\n  raise")
 run('assert digest('+repr(target)+')=='+repr(sha(before))+'\nassert not exists('+repr(stage)+') and not exists('+repr(backup)+')')
 t.fs_writefile(stage,data)
 run('assert digest('+repr(stage)+')=='+repr(sha(data))+'\ncompile(open('+repr(stage)+",'rb').read(),"+repr(target)+",'exec')")
 run('os.rename('+repr(target)+','+repr(backup)+')\ntry:\n os.rename('+repr(stage)+','+repr(target)+')\n assert digest('+repr(target)+')=='+repr(sha(data))+'\nexcept Exception:\n if exists('+repr(target)+'):os.rename('+repr(target)+','+repr(stage)+')\n os.rename('+repr(backup)+','+repr(target)+')\n raise\nif hasattr(os,"sync"):os.sync()')
 readback=t.fs_readfile(target)
 assert readback==data
 (out/'readback_calibration_write.py').write_bytes(readback)
 result.update(status='WRITTEN_READBACK_VERIFIED',hardware_rewritten=True,target=target,
               target_sha256=sha(data),device_backup=backup)
 (out/'Applied_Rev1.json').write_text(json.dumps(result,indent=2),encoding='utf8')
 t.exec_raw_no_follow('import machine; machine.reset()')
 result['reset_submitted']=True
 print('AR_INTEGER_FIRMWARE_WRITTEN_READBACK_VERIFIED; RESET_SUBMITTED',flush=True)
finally:
 if resume:t.exec_raw_no_follow('app.run()')
 t.close()
 (out/'Applied_Rev1.json').write_text(json.dumps(result,indent=2),encoding='utf8')
