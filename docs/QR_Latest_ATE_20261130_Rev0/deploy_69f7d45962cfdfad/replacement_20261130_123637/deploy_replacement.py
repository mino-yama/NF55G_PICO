"""交換した親PicoへIDなしQR指令を配置。QR機能だけ有効化し他の設定は保持する。"""
import argparse,ctypes,hashlib,json,os,re,threading,time
from contextlib import contextmanager
from pathlib import Path
from short_transport import ShortTransport
ROOT=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico')
CASE=ROOT/'docs/QR_Latest_ATE_20261130_Rev0'
p=argparse.ArgumentParser();p.add_argument('--port',default='COM14');p.add_argument('--uid',default='2d35a1e11ac125e3')
args=p.parse_args();UID=args.uid.lower();PORT=args.port
assert UID in ('69f7d45962cfdfad','2d35a1e11ac125e3')
tag=time.strftime('%Y%m%d_%H%M%S')
OUT=CASE/('deploy_'+UID)/('replacement_'+tag)
STAGE='/_qr_latest_stage_'+tag;BEFORE='/_qr_latest_before_'+tag
manifest=json.loads((CASE/'source_manifest.json').read_text())
state={'status':'PREPARING','uid':UID,'port':PORT,'product_commands_sent':False,'connections':[]}
ops=[]
kernel=ctypes.WinDLL('kernel32',use_last_error=True)
kernel.GetCurrentProcess.restype=ctypes.c_void_p
kernel.TerminateProcess.argtypes=[ctypes.c_void_p,ctypes.c_uint]
handle=kernel.GetCurrentProcess()
HEADER='''import os,sys,machine,binascii,json,hashlib,gc
assert binascii.hexlify(machine.unique_id()).decode()=='''+repr(UID)+'''
def digest(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  while True:
   b=f.read(1024)
   if not b:break
   h.update(b)
 return binascii.hexlify(h.digest()).decode()
def exists(path):
 try:os.stat(path);return True
 except OSError as exc:
  if exc.args[0]==2:return False
  raise
a=getattr(sys.modules.get('src.main'),'active_app',None)
assert a is not None and not a._comm_busy() and not a.logger.test_running and not a.logger.active
assert getattr(a,'_integration_qr_v2',None) is None
'''
def sha(data):return hashlib.sha256(data).hexdigest()
def save():
    (OUT/'result.json').write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'operations.jsonl').write_text(''.join(json.dumps(op,ensure_ascii=False)+'\n' for op in ops),encoding='utf-8')
def execute(r,code):
    stdout,stderr=r.exec_raw(code,timeout=2)
    ops.append({'code':code,'stdout':stdout.decode('utf-8','replace'),'stderr':stderr.decode('utf-8','replace')})
    if stderr:raise RuntimeError(stderr.decode())
    return stdout.decode().strip()
@contextmanager
def connection(label):
    state['current_phase']=label;save();r=None;entered=False;flags={'reset':False};started=time.monotonic()
    def expired():
        os.write(2,('PORT_BUDGET_EXCEEDED '+label+'\n').encode());kernel.TerminateProcess(handle,72)
    guard=threading.Timer(6,expired);guard.daemon=True;guard.start()
    try:
        print('PORT_OPEN_BEGIN '+label,flush=True)
        r=ShortTransport(PORT);r.enter_raw_repl(soft_reset=False);entered=True
        execute(r,HEADER+"print('EXPECTED_PICO_IDLE')")
        yield r,flags
    finally:
        try:
            if entered and not flags['reset']:r.exec_raw_no_follow("import sys;sys.modules['src.main'].active_app.run()")
        finally:
            if r:r.close()
            guard.cancel();state['connections'].append({'phase':label,'seconds':time.monotonic()-started});save()
            print('PORT_RELEASED '+label,flush=True)
try:
    OUT.mkdir(parents=True);(OUT/'backup').mkdir();(OUT/'payload').mkdir()
    (OUT/'deploy_replacement.py').write_bytes(Path(__file__).read_bytes())
    (OUT/'short_transport.py').write_bytes(Path(__file__).with_name('short_transport.py').read_bytes())
    payload={item['path']:(CASE/'payload'/item['path']).read_bytes() for item in manifest}
    for item in manifest:
        assert sha(payload[item['path']])==item['after_sha256']==sha((ROOT/item['path']).read_bytes())
    with connection('read original files') as (r,flags):
        original={name:r.fs_readfile('/'+name,chunk_size=4096) for name in [item['path'] for item in manifest]+['src/config.py']}
    for item in manifest:
        assert sha(original[item['path']]) in (item['before_sha256'],item['after_sha256']),item['path']+' unexpected baseline'
    cfg=original['src/config.py'];updated=cfg
    for name in ('QR_HOST_ENABLED','QR_HOST_ARM_ENABLED'):
        updated,count=re.subn(rb'(?m)^('+name.encode()+rb')([ \t]*=[ \t]*)(?:True|False)(\r?)$',
            lambda m:m.group(1)+m.group(2)+b'True'+m.group(3),updated)
        assert count==1,name
    before_cfg={};after_cfg={};exec(cfg,before_cfg);exec(updated,after_cfg)
    cfg_changes=[k for k in before_cfg if not k.startswith('__') and before_cfg[k]!=after_cfg[k]]
    assert set(cfg_changes)<= {'QR_HOST_ENABLED','QR_HOST_ARM_ENABLED'}
    assert after_cfg['QR_HOST_ENABLED'] and after_cfg['QR_HOST_ARM_ENABLED']
    payload['src/config.py']=updated
    entries=[]
    for name,data in payload.items():
        path=OUT/'backup'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(original[name])
        path=OUT/'payload'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
        compile(data,name,'exec')
        entries.append({'path':name,'before_sha256':sha(original[name]),'after_sha256':sha(data)})
    state.update(manifest=entries,config_changes=cfg_changes,device_backup=BEFORE);save()
    with connection('stage compile swap reset') as (r,flags):
        execute(r,HEADER+"assert not exists("+repr(STAGE)+") and not exists("+repr(BEFORE)+")\nos.mkdir("+repr(STAGE)+")\nos.mkdir("+repr(BEFORE)+")")
        for item in entries:
            staged=STAGE+'/'+Path(item['path']).name
            r.fs_writefile(staged,payload[item['path']],chunk_size=4096)
            execute(r,HEADER+"assert digest("+repr(staged)+")=="+repr(item['after_sha256'])+"\ngc.collect()\ncompile(open("+repr(staged)+",'rb').read(),"+repr(item['path'])+",'exec')\ngc.collect()")
        code=HEADER+'entries='+repr(entries)+'\n'
        code+='''moves=[]
try:
 for item in entries:
  path='/'+item['path'];name=path.rsplit('/',1)[-1]
  assert digest(path)==item['before_sha256']
  source='''+repr(STAGE)+'''+ '/'+name;backup='''+repr(BEFORE)+'''+ '/'+name
  os.rename(path,backup);moves.append((path,backup))
  os.rename(source,path);moves.append((source,path))
 for item in entries:assert digest('/'+item['path'])==item['after_sha256']
except Exception:
 for source,dest in reversed(moves):os.rename(dest,source)
 raise
print('SWAP_VERIFIED')
'''
        assert execute(r,code).endswith('SWAP_VERIFIED')
        state['status']='FILES_COMPILE_AND_HASH_VERIFIED_RESET_PENDING'
        r.exec_raw_no_follow('import machine;machine.reset()');flags['reset']=True;state['reset_submitted']=True
    time.sleep(5)
    with connection('boot and no-ID query verification') as (r,flags):
        code=HEADER+'entries='+repr(entries)+'\n'
        code+='''for item in entries:assert digest('/'+item['path'])==item['after_sha256']
from src.command_parser import parse_ate_command
for q in ('QR_GET?','QR_DATA?','QR_WRITE'):assert parse_ate_command(q).payload is None
import src.config as cfg
assert cfg.QR_HOST_ENABLED and cfg.QR_HOST_ARM_ENABLED
assert a.qr_write.transport is not None and a.qr_write.arm_host
assert a.protocol.last_result is None
checks={q:a.execute_ate_line(q) for q in ('*IDN?','COMM_STATUS?','PICO_SELF_CHECK?','SD_STATUS?','QR_GET?','QR_DATA?','QR_WRITE')}
for q in ('QR_GET?','QR_DATA?','QR_WRITE'):assert checks[q]=='ERR:QR_NO_TRIAL'
assert checks['*IDN?']=='NF55G_PICO_FIXTURE,Rev.0' and a.protocol.last_result is None
print(json.dumps({'uid':binascii.hexlify(machine.unique_id()).decode(),'checks':checks,'qr_transport_ready':a.qr_write.transport is not None,'qr_arm_enabled':a.qr_write.arm_host,'qr_error':getattr(a,'qr_error',None),'config_sha256':digest('/src/config.py'),'product_transactions_sent':False}))
'''
        verification=json.loads(execute(r,code));state['runtime_verification']=verification
    state['status']='DEPLOYED_QR_ENABLED_NO_ID_BOOT_VERIFIED_APP_RESUMED';save()
    print(json.dumps({'status':state['status'],'records':str(OUT),'max_port_seconds':max(c['seconds'] for c in state['connections']),'checks':verification['checks']},ensure_ascii=False,indent=2),flush=True)
except Exception as exc:
    state.update(status='STOPPED',error=repr(exc))
    if OUT.exists():save()
    raise
