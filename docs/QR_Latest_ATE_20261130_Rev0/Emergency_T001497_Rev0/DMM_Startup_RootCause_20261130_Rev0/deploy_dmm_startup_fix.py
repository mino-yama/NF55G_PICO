"""起動対策は親の中継adapter1ファイルだけ。個体configとHOST FWは保持する。"""
import argparse,ctypes,hashlib,json,os,threading,time
from contextlib import contextmanager
from pathlib import Path
from short_transport import ShortTransport
p=argparse.ArgumentParser();p.add_argument('--port',default='COM14');p.add_argument('--uid',default='2d35a1e11ac125e3');args=p.parse_args()
assert args.uid in ('2d35a1e11ac125e3','69f7d45962cfdfad')
root=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico')
base=root/'docs/QR_Latest_ATE_20261130_Rev0/Emergency_T001497_Rev0/DMM_Startup_RootCause_20261130_Rev0'
manifest=json.loads((base/'source_manifest.json').read_text(encoding='utf-8'))
name=manifest['path'];payload=(base/'external_instrument_link_after.py').read_bytes()
assert hashlib.sha256(payload).hexdigest()==manifest['after_sha256']
# 固定配置物のバイト列を使用。Windows checkoutの改行差だけはソース照合時に吸収する。
assert (root/name).read_bytes().replace(b'\r\n',b'\n')==payload.replace(b'\r\n',b'\n')
tag=time.strftime('%Y%m%d_%H%M%S');case=base/('Deploy_'+args.uid+'_'+tag);case.mkdir()
state={'status':'PREPARING','uid':args.uid,'port':args.port,'connections':[]};ops=[]
def save():
 (case/'result.json').write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
 (case/'operations.json').write_text(json.dumps(ops,ensure_ascii=False,indent=2),encoding='utf-8')
header="""import sys,machine,binascii,json,hashlib,gc,os
assert binascii.hexlify(machine.unique_id()).decode()==UID
a=sys.modules['src.main'].active_app
assert not a._comm_busy() and not a.logger.test_running and not a.logger.active
assert not a.server.pending and not a.server.tx and not a.external_link.busy
def digest(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  while True:
   b=f.read(1024)
   if not b:break
   h.update(b)
 return binascii.hexlify(h.digest()).decode()
""".replace('UID',repr(args.uid))
kernel=ctypes.WinDLL('kernel32');kernel.GetCurrentProcess.restype=ctypes.c_void_p;kernel.TerminateProcess.argtypes=[ctypes.c_void_p,ctypes.c_uint];handle=kernel.GetCurrentProcess()
def execute(r,code):
 stdout,stderr=r.exec_raw(code,timeout=2);ops.append({'code':code,'stdout':stdout.decode(),'stderr':stderr.decode()})
 if stderr:raise RuntimeError(stderr.decode())
 return stdout.decode().strip()
@contextmanager
def connection(phase):
 state['phase']=phase;save();started=time.monotonic();r=None;entered=False;flags={'reset':False}
 def expired():os.write(2,b'PORT_BUDGET_EXCEEDED\n');kernel.TerminateProcess(handle,72)
 guard=threading.Timer(5,expired);guard.daemon=True;guard.start()
 try:
  r=ShortTransport(args.port);r.enter_raw_repl(soft_reset=False);entered=True
  execute(r,header+"print('EXPECTED_IDLE_PARENT')")
  yield r,flags
 finally:
  try:
   if entered and not flags['reset']:r.exec_raw_no_follow("import sys;sys.modules['src.main'].active_app.run()")
  finally:
   if r:r.close()
   guard.cancel();state['connections'].append({'phase':phase,'seconds':round(time.monotonic()-started,3)});save()
try:
 with connection('backup') as (r,flags):
  original=r.fs_readfile('/'+name,chunk_size=4096)
  config=r.fs_readfile('/src/config.py',chunk_size=4096)
 assert hashlib.sha256(original).hexdigest()==manifest['before_sha256']
 config_hash=hashlib.sha256(config).hexdigest()
 (case/'external_instrument_link_before.py').write_bytes(original)
 (case/'external_instrument_link_after.py').write_bytes(payload)
 (case/'config_preserved.py').write_bytes(config)
 state.update(config_sha256=config_hash,source_manifest=manifest,status='BACKED_UP');save()
 staged='/_dmm_startup_stage_'+tag+'.py';backup='/_dmm_startup_before_'+tag+'.py'
 with connection('compile swap reset') as (r,flags):
  r.fs_writefile(staged,payload,chunk_size=4096)
  code=header+'staged='+repr(staged)+'\nbackup='+repr(backup)+'\n'
  code+='assert digest(staged)=='+repr(manifest['after_sha256'])+'\nassert digest("/'+name+'") =='+repr(manifest['before_sha256'])+'\n'
  code+="gc.collect()\ncompile(open(staged,'rb').read(),staged,'exec')\ngc.collect()\nos.rename('/"+name+"',backup)\ntry:\n os.rename(staged,'/"+name+"')\nexcept Exception:\n os.rename(backup,'/"+name+"');raise\nassert digest('/"+name+"')=="+repr(manifest['after_sha256'])+"\nassert digest('/src/config.py')=="+repr(config_hash)+"\nprint('COMPILE_HASH_CONFIG_VERIFIED')"
  execute(r,code)
  state['status']='DEPLOYED_RESET_PENDING'
  r.exec_raw_no_follow('import machine;machine.reset()');flags['reset']=True
 print('RESET_SUBMITTED_PORT_RELEASED_WAIT_12_SECONDS',flush=True);time.sleep(12)
 with connection('boot verification') as (r,flags):
  code=header+"from src.external_instrument_link import ExternalInstrumentLink\nassert ExternalInstrumentLink.HELLO_RETRY_MS==100\nassert digest('/"+name+"')=="+repr(manifest['after_sha256'])+"\nassert digest('/src/config.py')=="+repr(config_hash)+"\nprint(json.dumps({'active_app':True,'external_link':a.external_link is not None,'external_error':a.external_error,'config_sha256':digest('/src/config.py'),'hello_retry_ms':ExternalInstrumentLink.HELLO_RETRY_MS}))"
  state['boot']=json.loads(execute(r,code))
 state['status']='DEPLOYED_BOOT_VERIFIED_COLD_POWER_TEST_PENDING';save()
 (case/'deploy_dmm_startup_fix.py').write_bytes(Path(__file__).read_bytes())
 print(json.dumps({'records':str(case),**state},ensure_ascii=False,indent=2))
except Exception as exc:
 state.update(status='STOPPED',error=repr(exc));save();raise
