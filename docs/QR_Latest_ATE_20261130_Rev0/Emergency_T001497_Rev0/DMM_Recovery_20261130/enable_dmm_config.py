import ctypes,hashlib,json,os,re,threading,time
from contextlib import contextmanager
from pathlib import Path
from short_transport import ShortTransport
root=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico')
tag=time.strftime('%Y%m%d_%H%M%S')
case=root/'docs/QR_Latest_ATE_20261130_Rev0/Emergency_T001497_Rev0/DMM_Recovery_20261130'/('Config_Enable_'+tag)
case.mkdir();state={'status':'PREPARING','uid':'2d35a1e11ac125e3','expected_host':'BFCF2EDB84B0B37F','connections':[]};ops=[]
kernel=ctypes.WinDLL('kernel32');kernel.GetCurrentProcess.restype=ctypes.c_void_p;kernel.TerminateProcess.argtypes=[ctypes.c_void_p,ctypes.c_uint];handle=kernel.GetCurrentProcess()
def save():
 (case/'result.json').write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
 (case/'operations.json').write_text(json.dumps(ops,ensure_ascii=False,indent=2),encoding='utf-8')
header="""import sys,machine,binascii,json,hashlib,gc,os
a=sys.modules['src.main'].active_app
assert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'
assert not a._comm_busy() and not a.logger.test_running and not a.logger.active
assert not a.server.pending and not a.server.tx
def digest(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  while True:
   data=f.read(1024)
   if not data:break
   h.update(data)
 return binascii.hexlify(h.digest()).decode()
"""
def execute(r,code):
 stdout,stderr=r.exec_raw(code,timeout=2);ops.append({'code':code,'stdout':stdout.decode(),'stderr':stderr.decode()})
 if stderr:raise RuntimeError(stderr.decode())
 return stdout.decode().strip()
@contextmanager
def connection(label):
 save();started=time.monotonic();r=None;entered=False;flags={'reset':False}
 def expired():os.write(2,b'PORT_BUDGET_EXCEEDED\n');kernel.TerminateProcess(handle,72)
 guard=threading.Timer(5,expired);guard.daemon=True;guard.start()
 try:
  r=ShortTransport('COM14');r.enter_raw_repl(soft_reset=False);entered=True
  execute(r,header+"print('EXPECTED_IDLE_PARENT')")
  yield r,flags
 finally:
  try:
   if entered and not flags['reset']:r.exec_raw_no_follow("import sys;sys.modules['src.main'].active_app.run()")
  finally:
   if r:r.close()
   guard.cancel();state['connections'].append({'phase':label,'seconds':round(time.monotonic()-started,3)});save()
try:
 with connection('backup config') as (r,flags):original=r.fs_readfile('/src/config.py',chunk_size=4096)
 before={};exec(original,before)
 assert before['EXTERNAL_HOST_CHIPID']=='BFCF2EDB84B0B37F' and before['EXTERNAL_INSTRUMENT_ENABLED'] is False
 updated,count=re.subn(rb'(?m)^(EXTERNAL_INSTRUMENT_ENABLED)([ \t]*=[ \t]*)False(\r?)$',lambda m:m[1]+m[2]+b'True'+m[3],original)
 assert count==1
 after={};exec(updated,after)
 changes=[key for key in before if not key.startswith('__') and before[key]!=after[key]]
 assert changes==['EXTERNAL_INSTRUMENT_ENABLED'];compile(updated,'config.py','exec')
 oldhash=hashlib.sha256(original).hexdigest();newhash=hashlib.sha256(updated).hexdigest()
 (case/'config_before.py').write_bytes(original);(case/'config_after.py').write_bytes(updated)
 state.update(changes=changes,before_sha256=oldhash,after_sha256=newhash,status='BACKUP_SAVED');save()
 staged='/_dmm_config_stage_'+tag+'.py';backup='/_dmm_config_before_'+tag+'.py'
 with connection('compile swap reset') as (r,flags):
  r.fs_writefile(staged,updated,chunk_size=4096)
  code=header+'staged='+repr(staged)+'\nbackup='+repr(backup)+'\n'
  code+='assert digest(staged)=='+repr(newhash)+'\nassert digest("/src/config.py")=='+repr(oldhash)+'\n'
  code+="gc.collect()\ncompile(open(staged,'rb').read(),staged,'exec')\nos.rename('/src/config.py',backup)\ntry:\n os.rename(staged,'/src/config.py')\n assert digest('/src/config.py')=="+repr(newhash)+"\nexcept Exception:\n os.rename(backup,'/src/config.py');raise\nprint('CONFIG_VERIFIED')"
  execute(r,code)
  state['status']='CONFIG_VERIFIED_RESET_PENDING'
  r.exec_raw_no_follow('import machine;machine.reset()');flags['reset']=True
 time.sleep(3)
 with connection('boot verification') as (r,flags):
  code=header+"from src import config as cfg\nassert digest('/src/config.py')=="+repr(newhash)+"\nassert cfg.EXTERNAL_INSTRUMENT_ENABLED and cfg.EXTERNAL_HOST_CHIPID=='BFCF2EDB84B0B37F'\nassert a.external_link is not None and a.external_error is None\nprint(json.dumps({'enabled':cfg.EXTERNAL_INSTRUMENT_ENABLED,'expected_host':cfg.EXTERNAL_HOST_CHIPID,'runtime_link_present':a.external_link is not None,'external_error':a.external_error,'test_running':a.logger.test_running,'logger_active':a.logger.active,'qr_enabled':cfg.QR_HOST_ENABLED,'qr_arm':cfg.QR_HOST_ARM_ENABLED}))"
  state['boot']=json.loads(execute(r,code))
 state['status']='DMM_CONFIG_ENABLED_BOOT_VERIFIED';save()
 (case/'enable_dmm_config.py').write_bytes(Path(__file__).read_bytes())
 print(json.dumps({'records':str(case),**state},ensure_ascii=False,indent=2))
except Exception as exc:
 state.update(status='STOPPED',error=repr(exc));save();raise
