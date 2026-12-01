"""Persist absolute ATE replies and hot-bind both main response paths; no product commands."""
import ast,hashlib,json
from pathlib import Path
from mpremote.transport_serial import SerialTransport
OUT=Path(__file__).resolve().parent
M=json.loads((OUT/'Manifest_Rev0.json').read_text(encoding='utf8'))
TARGET=M['target'];STAGE='/_ate_abs_response_stage_20261201_rev0.py';BACKUP='/_ate_abs_response_before_20261201_rev0.py'
data=(OUT/'payload/src/calibration_acquisition.py').read_bytes()
assert hashlib.sha256(data).hexdigest()==M['candidate_sha256']
source=data.decode('utf8')
node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='measurement_reply')
fn_source=ast.get_source_segment(source,node)+'\n'
(OUT/'measurement_reply_hotpatch.txt').write_text(fn_source,encoding='utf8')
t=SerialTransport(M['port'],timeout=2);app_seen=False
def execute(code):
 out,err=t.exec_raw(code,timeout=40)
 with (OUT/'deployment_operations.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps({'code':code,'stdout':out.decode('utf8','replace'),'stderr':err.decode('utf8','replace')},ensure_ascii=False)+'\n')
 if err:raise RuntimeError(err.decode('utf8','replace'))
 return out.decode()
def evaluate(expr):return json.loads(execute('print(json.dumps('+expr+'))').strip().splitlines()[-1])
try:
 t.enter_raw_repl(soft_reset=False)
 execute('''import os,sys,machine,binascii,hashlib,json,gc
assert binascii.hexlify(machine.unique_id()).decode()=='''+repr(M['uid'])+'''
app=getattr(sys.modules.get('src.main'),'active_app',None)
assert app is not None
''')
 app_seen=True
 execute('''assert not app._comm_busy(), 'active communication; retry when idle'
import src.calibration_acquisition as acq_module
main_module=sys.modules['src.main']
def digest(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  while True:
   b=f.read(512)
   if not b:break
   h.update(b)
 return binascii.hexlify(h.digest()).decode()
def absent(path):
 try:os.stat(path);return False
 except OSError as e:
  if e.args[0]==2:return True
  raise
''')
 state_expr="{'trial_id':app.logger.trial_id,'test_running':app.logger.test_running,'logger_active':app.logger.active,'sd_status':app.logger.sd_status,'generation':app.measurements._generation,'measurement_count':len(app.measurements._values),'query_marks':repr(app.calibration_write.queried) if app.calibration_write else None,'calibration_enabled':sys.modules['src.config'].CALIBRATION_SAMPLE_ENABLED}"
 before=evaluate(state_expr)
 paths=evaluate("['/src/'+n for n in os.listdir('/src') if n.endswith(('.py','.mpy')) and not os.stat('/src/'+n)[0]&0x4000]+['/main.py','/calibration_limits.py']")
 hashes=evaluate('{p:digest(p) for p in '+repr(paths)+'}')
 assert hashes[TARGET]==M['before_sha256'],'Unexpected target version'
 old=t.fs_readfile(TARGET)
 (OUT/'device_calibration_acquisition_before.py').write_bytes(old)
 (OUT/'Device_Before_Rev0.json').write_text(json.dumps({'hashes':hashes,'state':before},indent=2),encoding='utf8')
 execute('assert absent('+repr(STAGE)+') and absent('+repr(BACKUP)+')')
 t.fs_writefile(STAGE,data)
 execute('gc.collect()\nassert digest('+repr(STAGE)+')=='+repr(M['candidate_sha256'])+"\ncompile(open("+repr(STAGE)+",'rb').read(),'calibration_acquisition.py','exec')")
 swap='old_reply=acq_module.measurement_reply\nold_main_reply=main_module.measurement_reply\nos.rename('+repr(TARGET)+','+repr(BACKUP)+')\ntry:\n os.rename('+repr(STAGE)+','+repr(TARGET)+')\n exec('+repr(fn_source)+',acq_module.__dict__)\n main_module.measurement_reply=acq_module.measurement_reply\n assert main_module.measurement_reply is acq_module.measurement_reply\n assert digest('+repr(TARGET)+')=='+repr(M['candidate_sha256'])+'\nexcept Exception:\n if not absent('+repr(TARGET)+'):os.rename('+repr(TARGET)+','+repr(STAGE)+')\n os.rename('+repr(BACKUP)+','+repr(TARGET)+')\n acq_module.measurement_reply=old_reply\n main_module.measurement_reply=old_main_reply\n raise\nif hasattr(os,"sync"):os.sync()\nprint("ATE_ABSOLUTE_REPLY_APPLIED")'
 assert 'ATE_ABSOLUTE_REPLY_APPLIED' in execute(swap)
 execute('''from src.calibration_measurement import CalibrationMeasurements
v=CalibrationMeasurements()
v.start_trial()
vt=v.begin('BATT_CHG','A')
assert v.complete(vt,bytes.fromhex('2d3030302e38303836452d30330d0a'),'-000.8086E+00','mV')
assert acq_module.measurement_reply(v,vt)=='0.8086'
assert main_module.measurement_reply(v,vt)=='0.8086'
assert v.get(vt)['value_text']=='-000.8086E+00'
assert '-000.8086E+00:mV:' in acq_module.measurement_detail(v,vt)
v.end_trial()
print('BOTH_RESPONSE_PATHS_0.8086_VERIFIED')
''')
 readback=t.fs_readfile(TARGET);assert readback==data
 (OUT/'device_calibration_acquisition_readback.py').write_bytes(readback)
 expected=dict(hashes);expected[TARGET]=M['candidate_sha256']
 actual=evaluate('{p:digest(p) for p in '+repr(paths)+'}')
 assert actual==expected
 after=evaluate(state_expr);assert after==before
 result={'status':'DEPLOYED_ABSOLUTE_ATE_REPLY','uid':M['uid'],'port':M['port'],'target':TARGET,'sha256':M['candidate_sha256'],'verified_file_count':len(actual),'hashes':actual,'before':before,'after':after,'response_verified':'0.8086','signed_cache_preserved':True,'ad_ar_sent':False,'reset_performed':False,'resumed':False,'device_backup':BACKUP}
 (OUT/'Deployment_Result_Rev0.json').write_text(json.dumps(result,indent=2),encoding='utf8')
 print(json.dumps({k:v for k,v in result.items() if k!='hashes'},indent=2),flush=True)
finally:
 if app_seen:t.exec_raw_no_follow('app.run()')
 t.close()
 if (OUT/'Deployment_Result_Rev0.json').exists():
  result=json.loads((OUT/'Deployment_Result_Rev0.json').read_text(encoding='utf8'));result['resumed']=True
  (OUT/'Deployment_Result_Rev0.json').write_text(json.dumps(result,indent=2),encoding='utf8')
