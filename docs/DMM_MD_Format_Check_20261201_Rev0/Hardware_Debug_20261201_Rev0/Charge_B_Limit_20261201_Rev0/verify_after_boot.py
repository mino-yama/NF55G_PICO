"""初期化時間を確保して、書込み済み校正設定を再確認する。"""
import hashlib,json,time,sys
from pathlib import Path
from mpremote.transport_serial import SerialTransport
out=Path(__file__).resolve().parent
result=json.loads((out/'Deployment_Result_Rev0.json').read_text(encoding='utf8'))
expected=result['before_hashes'].copy()
expected['/calibration_limits.py']=result['parameters_sha256']
t=SerialTransport('COM14',timeout=2)
resume=False
def run(code):
 a,b=t.exec_raw(code,timeout=45)
 with (out/'verify_operations.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps({'code':code,'stdout':a.decode('utf8','replace'),'stderr':b.decode('utf8','replace')})+'\n')
 if b:raise RuntimeError(b.decode('utf8','replace'))
 return a.decode('utf8','replace')
def get(expr):
 text=run("print(chr(10)+'__JSON__'+json.dumps("+expr+")+'__END__')")
 return json.loads(text.rsplit('__JSON__',1)[1].split('__END__')[0])
try:
 if '--no-reset' not in sys.argv:
  t.enter_raw_repl(soft_reset=False)
  run("import sys,machine,binascii\nassert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'\napp=getattr(sys.modules.get('src.main'),'active_app',None)\nassert app is None or not app._comm_busy()")
  t.exec_raw_no_follow('import machine; machine.reset()')
  t.close()
  time.sleep(10)
  t=SerialTransport('COM14',timeout=2)
 for attempt in range(3):
  try:
   t.enter_raw_repl(soft_reset=False)
   break
  except Exception:
   if attempt==2:raise
   time.sleep(1)
 run("import sys,machine,binascii,json\nassert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'\napp=getattr(sys.modules.get('src.main'),'active_app',None)\nassert app is not None\nassert not app._comm_busy()")
 resume=True
 hashes={}
 for path,want in expected.items():
  actual=hashlib.sha256(t.fs_readfile(path)).hexdigest()
  assert actual==want,(path,actual,want)
  hashes[path]=actual
 run("from src import calibration_guard as guard\nfrom src.calibration_write import absolute_write_value,encode_ad_value\nassert guard.settings.SETTINGS_REV=='20261201-Rev0'\nassert guard.settings.BATT_CHG_B_UPPER==0.9\nchecks=[]\nfor point,text in [('B','-0.8086'),('B','0.9'),('B','0.9000000001'),('A','0.8086')]:\n magnitude=absolute_write_value(text)\n verdict=guard.check_value('BATT_CHG',point,magnitude,encode_ad_value(magnitude))\n checks.append([point,text,verdict or 'ALLOW'])\nassert [x[2] for x in checks]==['ALLOW','ALLOW','RANGE','RANGE']")
 result['initial_verification_error']=result.pop('error',None)
 result.update(status='APPLIED_REBOOT_VERIFIED',after_hashes=hashes,
  loaded_revision=get('guard.settings.SETTINGS_REV'),pure_guard_checks=get('checks'),
  limits=get("{target:{point:[getattr(guard.settings,target+'_'+point+'_LOWER'),getattr(guard.settings,target+'_'+point+'_UPPER')] for point in ('A','B')} for target in guard.TARGETS}"),
  sd_status=get('app.logger.sd_status'))
 print(json.dumps({'status':result['status'],'files_verified':len(hashes),'revision':result['loaded_revision'],'checks':result['pure_guard_checks'],'sd_status':result['sd_status']}),flush=True)
finally:
 if resume:
  t.exec_raw_no_follow('app.run()')
  result['app_resumed']=True
 t.close()
 (out/'Deployment_Result_Rev0.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
