"""Enable the existing calibration diagnostic gate, preserving the current trial; no AD/AR."""
import hashlib,json,re
from pathlib import Path
from mpremote.transport_serial import SerialTransport
OUT=Path(__file__).resolve().parent
UID='2d35a1e11ac125e3'
STAGE='/_cal_enable_stage_20261201_rev0.py'
BACKUP='/_cal_config_before_20261201_rev0.py'
t=SerialTransport('COM14',timeout=2)
app_seen=False
resumed=False
def sha(b):return hashlib.sha256(b).hexdigest()
def execute(code):
    out,err=t.exec_raw(code,timeout=30)
    with (OUT/'operations.jsonl').open('a',encoding='utf8') as f:
        f.write(json.dumps({'code':code,'stdout':out.decode('utf8','replace'),'stderr':err.decode('utf8','replace')},ensure_ascii=False)+'\n')
    if err:raise RuntimeError(err.decode('utf8','replace'))
    return out.decode()
def evaluate(expr):return json.loads(execute('print(json.dumps('+expr+'))').strip().splitlines()[-1])
try:
    t.enter_raw_repl(soft_reset=False)
    execute('''import sys,os,machine,binascii,hashlib,json,gc
assert binascii.hexlify(machine.unique_id()).decode() == '2d35a1e11ac125e3'
app=getattr(sys.modules.get('src.main'),'active_app',None)
assert app is not None
''')
    app_seen=True
    execute('''assert not app._comm_busy(), 'active communication; retry after idle'
assert app.protocol is not None
from src import config as cfg
from src.calibration_write import SampleCalibrationWrite
assert cfg.CALIBRATION_SAMPLE_ENABLED is False
assert app.calibration_write is None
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
    before=evaluate("{'trial_id':app.logger.trial_id,'test_running':app.logger.test_running,'logger_active':app.logger.active,'sd_status':app.logger.sd_status,'measurement_generation':app.measurements._generation,'measurement_count':len(app.measurements._values),'config_enabled':cfg.CALIBRATION_SAMPLE_ENABLED,'runtime_enabled':app.calibration_write is not None}")
    data=t.fs_readfile('/src/config.py')
    (OUT/'config_before.py').write_bytes(data)
    updated,count=re.subn(rb'(?m)^(CALIBRATION_SAMPLE_ENABLED[ \t]*=[ \t]*)False([ \t]*(?:#[^\r\n]*)?\r?)$',rb'\g<1>True\2',data)
    assert count==1,count
    old={};new={};exec(data,old);exec(updated,new)
    assert set(old)==set(new)
    assert {k for k in old if not k.startswith('__') and old[k]!=new[k]}=={'CALIBRATION_SAMPLE_ENABLED'}
    (OUT/'config_candidate.py').write_bytes(updated)
    execute("assert absent("+repr(STAGE)+") and absent("+repr(BACKUP)+")\nassert digest('/src/config.py')=="+repr(sha(data)))
    t.fs_writefile(STAGE,updated)
    execute("gc.collect()\nassert digest("+repr(STAGE)+")=="+repr(sha(updated))+"\ncompile(open("+repr(STAGE)+",'rb').read(),'config.py','exec')\nnew_calibration=SampleCalibrationWrite(app.measurements,app.protocol,app.cache,app.logger)\nassert new_calibration.measurements is app.measurements\nassert not app._comm_busy()")
    swap="""os.rename('/src/config.py',"""+repr(BACKUP)+""")
try:
 os.rename("""+repr(STAGE)+""",'/src/config.py')
 assert digest('/src/config.py')=="""+repr(sha(updated))+"""
 cfg.CALIBRATION_SAMPLE_ENABLED=True
 app.calibration_write=new_calibration
 assert app.calibration_write is not None
except Exception:
 cfg.CALIBRATION_SAMPLE_ENABLED=False
 app.calibration_write=None
 if not absent('/src/config.py'):os.rename('/src/config.py',"""+repr(STAGE)+""")
 os.rename("""+repr(BACKUP)+""",'/src/config.py')
 raise
if hasattr(os,'sync'):os.sync()
print('PERSISTENT_FLAG_AND_LIVE_CALIBRATION_ENABLED')
"""
    assert 'PERSISTENT_FLAG_AND_LIVE_CALIBRATION_ENABLED' in execute(swap)
    readback=t.fs_readfile('/src/config.py')
    assert readback==updated
    (OUT/'config_readback.py').write_bytes(readback)
    after=evaluate("{'trial_id':app.logger.trial_id,'test_running':app.logger.test_running,'logger_active':app.logger.active,'sd_status':app.logger.sd_status,'measurement_generation':app.measurements._generation,'measurement_count':len(app.measurements._values),'config_enabled':cfg.CALIBRATION_SAMPLE_ENABLED,'runtime_enabled':app.calibration_write is not None,'query_marks':len(app.calibration_write.queried)}")
    assert all(before[k]==after[k] for k in ('trial_id','test_running','logger_active','measurement_generation','measurement_count'))
    result={'status':'ENABLED_VERIFIED','uid':UID,'port':'COM14','before':before,'after':after,'before_sha256':sha(data),'after_sha256':sha(readback),'changed_settings':['CALIBRATION_SAMPLE_ENABLED'],'device_backup':BACKUP,'reset_performed':False,'ad_ar_commands_sent':False}
    (OUT/'Enabled_Result_Rev0.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps(result,indent=2),flush=True)
finally:
    if app_seen:
        t.exec_raw_no_follow('app.run()')
        resumed=True
    t.close()
    print('APP_RESUMED='+str(resumed),flush=True)
