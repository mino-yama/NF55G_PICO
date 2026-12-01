"""Stage and hot-apply absolute-write firmware while preserving the active fixture trial."""
import hashlib,json
from pathlib import Path
from mpremote.transport_serial import SerialTransport
OUT=Path(__file__).resolve().parent
M=json.loads((OUT/'Manifest_Rev0.json').read_text(encoding='utf8'))
STAGE='/_absolute_write_stage_20261201_rev0.py'
BACKUP='/_absolute_write_before_20261201_rev0.py'
TARGET=M['target']
def sha(b):return hashlib.sha256(b).hexdigest()
t=SerialTransport('COM14',timeout=2)
app_seen=False
def execute(code):
    out,err=t.exec_raw(code,timeout=40)
    with (OUT/'deployment_operations.jsonl').open('a',encoding='utf8') as f:
        f.write(json.dumps({'code':code,'stdout':out.decode('utf8','replace'),'stderr':err.decode('utf8','replace')},ensure_ascii=False)+'\n')
    if err:raise RuntimeError(err.decode('utf8','replace'))
    return out.decode()
def evaluate(expr):return json.loads(execute('print(json.dumps('+expr+'))').strip().splitlines()[-1])
try:
    t.enter_raw_repl(soft_reset=False)
    execute('''import os,sys,machine,binascii,hashlib,json,gc
assert binascii.hexlify(machine.unique_id()).decode() == '''+repr(M['uid'])+'''
app=getattr(sys.modules.get('src.main'),'active_app',None)
assert app is not None
''')
    app_seen=True
    execute('''assert not app._comm_busy(), 'active communication; retry only after idle'
assert app.calibration_write is not None
assert sys.modules['src.config'].CALIBRATION_SAMPLE_ENABLED is True
import src.calibration_write as cal_module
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
    before=evaluate("{'trial_id':app.logger.trial_id,'test_running':app.logger.test_running,'logger_active':app.logger.active,'measurement_generation':app.measurements._generation,'measurement_count':len(app.measurements._values),'query_marks':repr(app.calibration_write.queried),'sd_status':app.logger.sd_status}")
    paths=evaluate("['/src/'+n for n in os.listdir('/src') if n.endswith(('.py','.mpy')) and not os.stat('/src/'+n)[0]&0x4000]+['/main.py','/calibration_limits.py']")
    hashes=evaluate('{p:digest(p) for p in '+repr(paths)+'}')
    assert hashes[TARGET]==M['before_sha256']
    assert hashes['/src/config.py']==M['config_sha256']
    old=t.fs_readfile(TARGET);assert sha(old)==M['before_sha256']
    (OUT/'device_calibration_write_before.py').write_bytes(old)
    (OUT/'Device_Before_Rev0.json').write_text(json.dumps({'state':before,'hashes':hashes},indent=2),encoding='utf8')
    data=(OUT/'payload/src/calibration_write.py').read_bytes();assert sha(data)==M['candidate_sha256']
    execute('assert absent('+repr(STAGE)+') and absent('+repr(BACKUP)+')')
    t.fs_writefile(STAGE,data)
    execute("gc.collect()\nassert digest("+repr(STAGE)+")=="+repr(M['candidate_sha256'])+"\ncompile(open("+repr(STAGE)+",'rb').read(),'calibration_write.py','exec')\ngc.collect()")
    swap="assert digest("+repr(TARGET)+")=="+repr(M['before_sha256'])+"\nassert not app._comm_busy()\nold_calibration=app.calibration_write\nold_class=cal_module.SampleCalibrationWrite\nos.rename("+repr(TARGET)+","+repr(BACKUP)+")\ntry:\n os.rename("+repr(STAGE)+","+repr(TARGET)+")\n exec(open("+repr(TARGET)+").read(),cal_module.__dict__)\n new_calibration=cal_module.SampleCalibrationWrite(app.measurements,app.protocol,app.cache,app.logger)\n new_calibration.queried=old_calibration.queried\n app.calibration_write=new_calibration\n main_module.SampleCalibrationWrite=cal_module.SampleCalibrationWrite\n assert cal_module.absolute_write_value('-001.8500E-03')=='001.8500E-03'\n assert binascii.hexlify(cal_module.encode_ad_value(cal_module.absolute_write_value('-1.85'))).decode()=='3feccccd'\n assert app.calibration_write.queried is old_calibration.queried\n assert digest("+repr(TARGET)+")=="+repr(M['candidate_sha256'])+"\nexcept Exception:\n if not absent("+repr(TARGET)+"):os.rename("+repr(TARGET)+","+repr(STAGE)+")\n os.rename("+repr(BACKUP)+","+repr(TARGET)+")\n exec(open("+repr(TARGET)+").read(),cal_module.__dict__)\n app.calibration_write=old_calibration\n main_module.SampleCalibrationWrite=old_class\n raise\nif hasattr(os,'sync'):os.sync()\nprint('ABSOLUTE_WRITE_INSTALLED_AND_HOT_APPLIED')"
    assert 'ABSOLUTE_WRITE_INSTALLED_AND_HOT_APPLIED' in execute(swap)
    readback=t.fs_readfile(TARGET);assert readback==data
    (OUT/'device_calibration_write_readback.py').write_bytes(readback)
    expected=dict(hashes);expected[TARGET]=M['candidate_sha256']
    after_hashes=evaluate('{p:digest(p) for p in '+repr(paths)+'}')
    assert after_hashes==expected,'unexpected file change'
    after=evaluate("{'trial_id':app.logger.trial_id,'test_running':app.logger.test_running,'logger_active':app.logger.active,'measurement_generation':app.measurements._generation,'measurement_count':len(app.measurements._values),'query_marks':repr(app.calibration_write.queried),'sd_status':app.logger.sd_status}")
    assert before==after,'trial state changed'
    result={'status':'DEPLOYED_AND_HOT_APPLIED','uid':M['uid'],'port':'COM14','target':TARGET,
      'before':before,'after':after,'verified_file_count':len(paths),'hashes':after_hashes,
      'candidate_sha256':sha(readback),'device_backup':BACKUP,'real_ad_ar_sent':False,'reset_performed':False,
      'micropython_absolute_float32_hex':'3FECCCCD','resumed':False}
    (OUT/'Deployment_Result_Rev0.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in result.items() if k!='hashes'},indent=2),flush=True)
finally:
    if app_seen:t.exec_raw_no_follow('app.run()')
    t.close()
    if (OUT/'Deployment_Result_Rev0.json').exists():
        result=json.loads((OUT/'Deployment_Result_Rev0.json').read_text(encoding='utf8'))
        result['resumed']=True
        (OUT/'Deployment_Result_Rev0.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print('APP_RESUMED='+str(app_seen),flush=True)
