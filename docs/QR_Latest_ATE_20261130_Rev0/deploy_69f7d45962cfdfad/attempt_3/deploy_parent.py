"""QR ID省略の変更3件だけを既知親Picoへ配置。個体別configとSDを維持する。"""
import argparse,hashlib,json,time,os,threading
from contextlib import contextmanager
from pathlib import Path
from short_transport import ShortTransport
REPO=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico')
CASE=REPO/'docs/QR_Latest_ATE_20261130_Rev0'
parser=argparse.ArgumentParser();parser.add_argument('--port',required=True);parser.add_argument('--uid',required=True);parser.add_argument('--attempt',type=int,default=1)
args=parser.parse_args();uid=args.uid.lower()
assert uid in ('69f7d45962cfdfad','2d35a1e11ac125e3')
BASE=CASE/('deploy_'+uid)
OUT=BASE if args.attempt==1 else BASE/('attempt_'+str(args.attempt))
STAGE='/_qr_latest_stage_20261130';BACKUP='/_qr_latest_before_20261130'
state={'status':'PREPARING','uid':uid,'port':args.port,'product_commands_sent':False,'connections':[]}
manifest=json.loads((CASE/'source_manifest.json').read_text(encoding='utf-8'))
HEADER='''import sys,os,json,machine,binascii,hashlib,gc
assert binascii.hexlify(machine.unique_id()).decode()=='''+repr(uid)+'''
def digest(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  while True:
   b=f.read(512)
   if not b:break
   h.update(b)
 return binascii.hexlify(h.digest()).decode()
def exists(path):
 try:os.stat(path);return True
 except OSError as exc:
  if exc.args[0]==2:return False
  raise
'''
def sha(data):return hashlib.sha256(data).hexdigest()
def save():(OUT/'result.json').write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
def execute(r,code,timeout=5):
    stdout,stderr=r.exec_raw(code,timeout=timeout)
    with (OUT/'operations.jsonl').open('a',encoding='utf-8') as log:
        log.write(json.dumps({'code':code,'stdout':stdout.decode('utf-8','replace'),'stderr':stderr.decode('utf-8','replace')},ensure_ascii=False)+'\n')
    if stderr:raise RuntimeError(stderr.decode())
    return stdout.decode().strip()
@contextmanager
def connect(label, idle=True):
    r=None;entered=False;started=time.monotonic();flag={'reset':False}
    state['current_phase']=label;state['port_budget_seconds']=4;save()
    def expired():
        os.write(2,('PORT_DEADLINE_EXCEEDED: '+label+'; stop without further commands\n').encode())
        os._exit(72)  # OS側open/closeが止まっても、今回の専用プロセスだけを終了する。
    guard=threading.Timer(4,expired);guard.daemon=True;guard.start()
    try:
        r=ShortTransport(args.port);r.enter_raw_repl(soft_reset=False);entered=True
        code=HEADER
        if idle:
            code+="a=getattr(sys.modules.get('src.main'),'active_app',None)\nassert a is not None\nassert not a._comm_busy() and not a.logger.test_running and not a.logger.active\nassert getattr(a,'_integration_qr_v2',None) is None\n"
        execute(r,code+"print('TARGET_IDLE_VERIFIED')",timeout=3)
        yield r,flag
    finally:
        try:
            if entered and not flag['reset']:
                r.exec_raw_no_follow("import sys\na=getattr(sys.modules.get('src.main'),'active_app',None)\nif a is not None:a.run()")
        finally:
            if r:r.close()
            guard.cancel()
            state['connections'].append({'phase':label,'seconds':time.monotonic()-started});save()
            print('PORT_RELEASED '+label,flush=True)
try:
    assert not OUT.exists(),'Existing deployment evidence must not be overwritten'
    OUT.mkdir(parents=True);(OUT/'backup').mkdir();(OUT/'payload').mkdir()
    (OUT/'deploy_parent.py').write_bytes(Path(__file__).read_bytes())
    (OUT/'short_transport.py').write_bytes(Path(__file__).with_name('short_transport.py').read_bytes())
    cfg=None
    for item in manifest:
        path='/'+item['path'];data=(CASE/'payload'/item['path']).read_bytes()
        assert sha(data)==item['after_sha256']
        with connect('backup '+path) as (r,flag):
            old=r.fs_readfile(path,chunk_size=2048)
            assert sha(old)==item['before_sha256'],path+' differs from inspected baseline'
            if cfg is None:cfg=r.fs_readfile('/src/config.py',chunk_size=2048)
        (OUT/'backup'/Path(path).name).write_bytes(old)
        (OUT/'payload'/Path(path).name).write_bytes(data)
    (OUT/'config_preserved.py').write_bytes(cfg)
    cfg_sha=sha(cfg);state['config_sha256_preserved']=cfg_sha;save()
    with connect('create stage') as (r,flag):
        execute(r,HEADER+"assert not exists("+repr(STAGE)+") and not exists("+repr(BACKUP)+")\nos.mkdir("+repr(STAGE)+")\nos.mkdir("+repr(BACKUP)+")")
    for item in manifest:
        path='/'+item['path'];name=Path(path).name;data=(CASE/'payload'/item['path']).read_bytes()
        with connect('stage '+path) as (r,flag):
            r.fs_writefile(STAGE+'/'+name,data,chunk_size=2048)
            execute(r,HEADER+"assert digest("+repr(STAGE+'/'+name)+")=="+repr(item['after_sha256'])+
                    "\ngc.collect()\ncompile(open("+repr(STAGE+'/'+name)+",'rb').read(),"+repr(path)+",'exec')\ngc.collect()")
    with connect('swap and reboot') as (r,flag):
        code=HEADER+'entries='+repr(manifest)+'\n'
        code+="assert digest('/src/config.py')=="+repr(cfg_sha)+'\n'
        code+='''for item in entries:
 path='/'+item['path'];name=path.rsplit('/',1)[-1]
 assert digest(path)==item['before_sha256']
 assert digest('''+repr(STAGE)+'''+ '/'+name)==item['after_sha256']
moves=[]
try:
 for item in entries:
  path='/'+item['path'];name=path.rsplit('/',1)[-1]
  dest='''+repr(BACKUP)+'''+ '/'+name
  os.rename(path,dest);moves.append((path,dest))
  source='''+repr(STAGE)+'''+ '/'+name
  os.rename(source,path);moves.append((source,path))
 for item in entries:assert digest('/'+item['path'])==item['after_sha256']
 assert digest('/src/config.py')=='''+repr(cfg_sha)+'''
except Exception:
 for source,dest in reversed(moves):os.rename(dest,source)
 raise
print('SWAP_AND_CONFIG_VERIFIED')
'''
        assert 'SWAP_AND_CONFIG_VERIFIED' in execute(r,code)
        state.update(status='CHANGED_FILES_HASH_AND_COMPILE_VERIFIED',manifest=manifest,device_backup=BACKUP);save()
        r.exec_raw_no_follow('import machine;machine.reset()');flag['reset']=True
        state['reset_submitted']=True
    time.sleep(5)
    with connect('boot verification') as (r,flag):
        code=HEADER+'entries='+repr(manifest)+'\n'
        code+='''for item in entries:assert digest('/'+item['path'])==item['after_sha256']
assert digest('/src/config.py')=='''+repr(cfg_sha)+'''
from src.command_parser import parse_ate_command
for command in ('QR_GET?','QR_DATA?','QR_WRITE'):assert parse_ate_command(command).payload is None
import src.config as cfg
a=sys.modules['src.main'].active_app
assert a.protocol.last_result is None
checks={q:a.execute_ate_line(q) for q in ('*IDN?','COMM_STATUS?','PICO_SELF_CHECK?','SD_STATUS?','LOG_DROP_COUNT?','QR_GET?','QR_DATA?','QR_WRITE')}
assert checks['*IDN?']=='NF55G_PICO_FIXTURE,Rev.0'
for q in ('QR_GET?','QR_DATA?','QR_WRITE'):assert checks[q]=='ERR:QR_NO_TRIAL'
assert a.protocol.last_result is None
print(json.dumps({'uid':binascii.hexlify(machine.unique_id()).decode(),'checks':checks,'config_sha256':digest('/src/config.py'),
 'settings':{k:getattr(cfg,k,None) for k in ('EXTERNAL_INSTRUMENT_ENABLED','EXTERNAL_HOST_CHIPID','QR_HOST_ENABLED','QR_HOST_ARM_ENABLED','CALIBRATION_SAMPLE_ENABLED','ATE_BAUDRATE','ATE_RESPONSE_TERMINATOR')},'qr_error':getattr(a,'qr_error',None),'nf55g_transaction_present':a.protocol.last_result is not None}))
'''
        verification=json.loads(execute(r,code))
        assert r.fs_readfile('/src/config.py',chunk_size=2048)==cfg
        (OUT/'runtime_verification.json').write_text(json.dumps(verification,ensure_ascii=False,indent=2),encoding='utf-8')
        state.update(status='DEPLOYED_BOOT_NO_ID_PARSER_VERIFIED_APP_RESUMED',runtime_verification=verification)
    save();print(json.dumps({'status':state['status'],'uid':uid,'checks':verification['checks'],'config_preserved':True,'max_port_seconds':max(c['seconds'] for c in state['connections'])},ensure_ascii=False,indent=2),flush=True)
except Exception as exc:
    state.update(status='STOPPED',error=repr(exc))
    if OUT.exists():save()
    raise
