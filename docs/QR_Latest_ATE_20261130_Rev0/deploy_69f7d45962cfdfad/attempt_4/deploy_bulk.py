"""転送を1接続にまとめ、再起動前の頻繁なCOM開閉を避ける。各接続は6秒で打切る。"""
import argparse,hashlib,json,os,threading,time
from contextlib import contextmanager
from pathlib import Path
from short_transport import ShortTransport
ROOT=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico')
CASE=ROOT/'docs/QR_Latest_ATE_20261130_Rev0'
p=argparse.ArgumentParser();p.add_argument('--port',required=True);p.add_argument('--uid',required=True);p.add_argument('--attempt',required=True)
a=p.parse_args();uid=a.uid.lower();assert uid in ('69f7d45962cfdfad','2d35a1e11ac125e3')
OUT=CASE/('deploy_'+uid)/('attempt_'+a.attempt)
manifest=json.loads((CASE/'source_manifest.json').read_text())
payload={item['path']:(CASE/'payload'/item['path']).read_bytes() for item in manifest}
STAGE='/_qr_latest_stage_20261130';OLD='/_qr_latest_before_20261130'
state={'status':'PREPARING','uid':uid,'port':a.port,'product_commands_sent':False,'connections':[]}
ops=[]
HEADER='''import sys,os,json,hashlib,binascii,machine,gc
assert binascii.hexlify(machine.unique_id()).decode()=='''+repr(uid)+'''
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
    out,err=r.exec_raw(code,timeout=2)
    ops.append({'code':code,'stdout':out.decode('utf-8','replace'),'stderr':err.decode('utf-8','replace')})
    if err:raise RuntimeError(err.decode())
    return out.decode().strip()
@contextmanager
def connection(label):
    state['current_phase']=label;save()
    r=None;entered=False;flags={'reset':False};started=time.monotonic()
    def expired():
        os.write(2,('PORT_DEADLINE_EXCEEDED '+label+'\n').encode());os._exit(72)
    guard=threading.Timer(6,expired);guard.daemon=True;guard.start()
    try:
        r=ShortTransport(a.port);r.enter_raw_repl(soft_reset=False);entered=True
        execute(r,HEADER+"print('IDLE_ID_VERIFIED')")
        yield r,flags
    finally:
        try:
            if entered and not flags['reset']:r.exec_raw_no_follow("import sys;sys.modules['src.main'].active_app.run()")
        finally:
            if r:r.close()
            guard.cancel()
            state['connections'].append({'phase':label,'seconds':time.monotonic()-started});save()
            print('PORT_RELEASED '+label,flush=True)
try:
    assert not OUT.exists();OUT.mkdir(parents=True);(OUT/'backup').mkdir()
    (OUT/'deploy_bulk.py').write_bytes(Path(__file__).read_bytes())
    (OUT/'short_transport.py').write_bytes(Path(__file__).with_name('short_transport.py').read_bytes())
    previous=CASE/('deploy_'+uid)/'attempt_3'
    # 1台目は書込み前に成功した退避を再利用。実機は次の接続で全hash照合する。
    if uid=='69f7d45962cfdfad' and (previous/'config_preserved.py').exists():
        backups={item['path']:(previous/'backup'/Path(item['path']).name).read_bytes() for item in manifest}
        cfg=(previous/'config_preserved.py').read_bytes()
        state['backup_source']=str(previous)
    else:
        with connection('read backup in one session') as (r,flags):
            backups={item['path']:r.fs_readfile('/'+item['path'],chunk_size=4096) for item in manifest}
            cfg=r.fs_readfile('/src/config.py',chunk_size=4096)
    for item in manifest:
        assert sha(backups[item['path']])==item['before_sha256']
        assert sha(payload[item['path']])==item['after_sha256']
        (OUT/'backup'/Path(item['path']).name).write_bytes(backups[item['path']])
    (OUT/'config_preserved.py').write_bytes(cfg);cfg_sha=sha(cfg)
    state['config_sha256_preserved']=cfg_sha;save()
    with connection('stage compile swap reset in one session') as (r,flags):
        code=HEADER+'entries='+repr(manifest)+'\n'
        code+="assert digest('/src/config.py')=="+repr(cfg_sha)+"\nfor item in entries:assert digest('/'+item['path'])==item['before_sha256']\n"
        code+="stage="+repr(STAGE)+"\nold="+repr(OLD)+"\n"
        code+="if not exists(stage):os.mkdir(stage)\nif not exists(old):os.mkdir(old)\nassert os.listdir(old)==[]\n"
        execute(r,code)
        for item in manifest:
            target=STAGE+'/'+Path(item['path']).name
            r.fs_writefile(target,payload[item['path']],chunk_size=4096)
            execute(r,HEADER+"assert digest("+repr(target)+")=="+repr(item['after_sha256'])+"\ngc.collect()\ncompile(open("+repr(target)+",'rb').read(),"+repr(item['path'])+",'exec')\ngc.collect()")
        code=HEADER+'entries='+repr(manifest)+'\n'
        code+="assert digest('/src/config.py')=="+repr(cfg_sha)+'\n'
        code+='''moves=[]
try:
 for item in entries:
  path='/'+item['path'];name=path.rsplit('/',1)[-1]
  assert digest(path)==item['before_sha256']
  source='''+repr(STAGE)+'''+ '/'+name;backup='''+repr(OLD)+'''+ '/'+name
  os.rename(path,backup);moves.append((path,backup))
  os.rename(source,path);moves.append((source,path))
 for item in entries:assert digest('/'+item['path'])==item['after_sha256']
 assert digest('/src/config.py')=='''+repr(cfg_sha)+'''
except Exception:
 for source,dest in reversed(moves):os.rename(dest,source)
 raise
print('SWAP_VERIFIED')
'''
        assert execute(r,code).endswith('SWAP_VERIFIED')
        state['status']='HASH_AND_COMPILE_VERIFIED_RESET_PENDING'
        r.exec_raw_no_follow('import machine;machine.reset()');flags['reset']=True;state['reset_submitted']=True
    time.sleep(5)
    with connection('post reset verification') as (r,flags):
        code=HEADER+'entries='+repr(manifest)+'\n'
        code+='''for item in entries:assert digest('/'+item['path'])==item['after_sha256']
assert digest('/src/config.py')=='''+repr(cfg_sha)+'''
from src.command_parser import parse_ate_command
for q in ('QR_GET?','QR_DATA?','QR_WRITE'):assert parse_ate_command(q).payload is None
assert a.protocol.last_result is None
checks={q:a.execute_ate_line(q) for q in ('*IDN?','COMM_STATUS?','PICO_SELF_CHECK?','SD_STATUS?','QR_GET?','QR_DATA?','QR_WRITE')}
assert checks['*IDN?']=='NF55G_PICO_FIXTURE,Rev.0'
for q in ('QR_GET?','QR_DATA?','QR_WRITE'):assert checks[q]=='ERR:QR_NO_TRIAL'
assert a.protocol.last_result is None
print(json.dumps({'uid':binascii.hexlify(machine.unique_id()).decode(),'checks':checks,'config_sha256':digest('/src/config.py'),'qr_error':getattr(a,'qr_error',None)}))
'''
        verification=json.loads(execute(r,code))
        assert r.fs_readfile('/src/config.py',chunk_size=4096)==cfg
        state['runtime_verification']=verification
    state['status']='DEPLOYED_BOOT_NO_ID_VERIFIED_APP_RESUMED';save()
    print(json.dumps({'status':state['status'],'uid':uid,'max_seconds':max(c['seconds'] for c in state['connections']),'checks':verification['checks']},ensure_ascii=False),flush=True)
except Exception as exc:
    state.update(status='STOPPED',error=repr(exc))
    if OUT.exists():save()
    raise
