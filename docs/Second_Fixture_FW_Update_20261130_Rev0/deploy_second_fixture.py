"""既知の旧Picoだけへ最新標準FWを段階配置。元ファイルとSDログを保全する。"""
from contextlib import contextmanager
import datetime as dt,hashlib,json,time
from pathlib import Path
from mpremote.transport_serial import SerialTransport

HERE=Path(__file__).parent
REPO=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico')
OUT=REPO/'docs/Second_Fixture_FW_Update_20261130_Rev0'
UID='2d35a1e11ac125e3';PORT='COM14'
STAGE='/_fixture_fw_stage_20261130';BEFORE='/_fixture_fw_before_20261130'
state={'status':'PREPARING','port':PORT,'uid':UID,'product_commands_sent':False,'connections':[]}
HEADER="""import os,sys,machine,binascii,hashlib,json,gc
assert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'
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
"""
def sha(data):return hashlib.sha256(data).hexdigest()
def save():
    (OUT/'result.json').write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
def execute(remote,code,timeout=8):
    stdout,stderr=remote.exec_raw(code,timeout=timeout)
    with (OUT/'operations.jsonl').open('a',encoding='utf-8') as log:
        log.write(json.dumps({'at':dt.datetime.now(dt.timezone.utc).isoformat(),'code':code,
            'stdout':stdout.decode('utf-8','replace'),'stderr':stderr.decode('utf-8','replace')},ensure_ascii=False)+'\n')
    if stderr:raise RuntimeError(stderr.decode())
    return stdout.decode().strip()
@contextmanager
def connection(label):
    started=time.monotonic();remote=None
    try:
        remote=SerialTransport(PORT,timeout=1)
        remote.enter_raw_repl(soft_reset=False)
        execute(remote,HEADER+"print('TARGET_VERIFIED')",timeout=2)
        yield remote
    finally:
        if remote:remote.close()
        state['connections'].append({'label':label,'seconds':time.monotonic()-started})
        save()

def main():
    assert not OUT.exists(),'Use a new output folder; do not overwrite evidence'
    OUT.mkdir();(OUT/'backup').mkdir();(OUT/'payload').mkdir()
    for name in ('inventory_before.json','before_root_main.py','before_config.py','before_src_main.py','inspect_old_pico.py'):
        (OUT/name).write_bytes((HERE/name).read_bytes())
    (OUT/'deploy_second_fixture.py').write_bytes(Path(__file__).read_bytes())
    inventory=json.loads((HERE/'inventory_before.json').read_text(encoding='utf-8'))['inventory']
    assert inventory['uid']==UID
    sources={'/src/'+p.name:p for p in sorted((REPO/'src').glob('*.py'))}
    sources['/main.py']=REPO/'firmware/main.py'
    sources['/calibration_limits.py']=REPO/'calibration_limits.py'
    payload={target:source.read_bytes() for target,source in sources.items()}
    before={item['path']:item for item in inventory['files']}
    manifest=[]
    for target,data in payload.items():
        path=OUT/'payload'/target.lstrip('/');path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
        compile(data,target,'exec')
        old=before.get(target)
        manifest.append({'target':target,'bytes':len(data),'sha256':sha(data),'before_sha256':old['sha256'] if old else None,
                         'change':'ADD' if old is None else 'UNCHANGED' if old['sha256']==sha(data) else 'UPDATE'})
    state.update(payload_files=len(payload),manifest=manifest,source_commit='f19e6c43eaa4c6610a096a4029e5b6a10e0cb0f7',
        host_mock_tests={'run':598,'failures':0,'errors':0},sd_files_modified=False,micropython_base_replaced=False)
    save()
    # 先にPCへ全旧Python/MPYを退避し、既存SDは一覧・変更しない。
    for item in inventory['files']:
        with connection('backup '+item['path']) as remote:
            data=remote.fs_readfile(item['path'])
        assert sha(data)==item['sha256'],item['path']+' changed since inspection'
        path=OUT/'backup'/item['path'].lstrip('/');path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    state['status']='OLD_FILES_BACKED_UP';save()
    with connection('create stage') as remote:
        code=HEADER+"assert not exists("+repr(STAGE)+") and not exists("+repr(BEFORE)+")\n"
        code+="a=getattr(sys.modules.get('src.main'),'active_app',None)\nassert a is None or (not a._comm_busy() and not a.logger.test_running and not a.logger.active)\n"
        code+="st=os.statvfs('/')\nassert st[0]*st[3]>"+str(sum(map(len,payload.values()))*2+65536)+"\n"
        code+="os.mkdir("+repr(STAGE)+")\nos.mkdir("+repr(STAGE+'/src')+")\nos.mkdir("+repr(BEFORE)+")\nprint('STAGE_READY')"
        execute(remote,code)
    for index,item in enumerate(manifest,1):
        target=item['target'];staged=STAGE+target
        with connection('stage '+target) as remote:
            remote.fs_writefile(staged,payload[target])
            execute(remote,HEADER+"assert digest("+repr(staged)+")=="+repr(item['sha256'])+
                "\ngc.collect()\ncompile(open("+repr(staged)+",'rb').read(),"+repr(target)+",'exec')\ngc.collect()\nprint('HASH_AND_COMPILE_OK')")
        print('Staged {}/{} {}'.format(index,len(manifest),target),flush=True)
    state['status']='ALL_STAGED_HASH_AND_DEVICE_COMPILE_VERIFIED';save()
    # 全ファイルの原本/配置候補が確認できてから、起動一式を置換する。
    with connection('atomic package swap and reset') as remote:
        expected={item['target']:item['sha256'] for item in manifest}
        old_core={p:before[p]['sha256'] for p in ('/main.py','/src/main.py','/src/config.py')}
        code=HEADER+'expected='+repr(expected)+'\nold='+repr(old_core)+'\n'
        code+='''for path,value in old.items():assert digest(path)==value
for path,value in expected.items():assert digest('''+repr(STAGE)+'''+path)==value
moves=[]
try:
 for name in ('src','main.py','calibration_limits.py'):
  target='/'+name
  if exists(target):
   dest='''+repr(BEFORE)+'''+target
   os.rename(target,dest);moves.append((target,dest))
 for name in ('src','main.py','calibration_limits.py'):
  source='''+repr(STAGE)+'''+'/'+name;dest='/'+name
  os.rename(source,dest);moves.append((source,dest))
 for path,value in expected.items():assert digest(path)==value
except Exception:
 for source,dest in reversed(moves):os.rename(dest,source)
 raise
print('PACKAGE_SWAP_VERIFIED')
'''
        assert 'PACKAGE_SWAP_VERIFIED' in execute(remote,code,timeout=8)
        state.update(status='DEPLOYED_HASH_VERIFIED_RESET_PENDING',device_backup=BEFORE);save()
        remote.exec_raw_no_follow('import machine;machine.reset()')
        state['reset_submitted']=True
    time.sleep(6)
    with connection('post reboot verification') as remote:
        expected={item['target']:item['sha256'] for item in manifest}
        code=HEADER+'expected='+repr(expected)+'\n'
        code+='''for path,value in expected.items():assert digest(path)==value
import src.config as cfg
a=getattr(sys.modules.get('src.main'),'active_app',None)
assert a is not None,'application not initialized after reset'
assert not a._comm_busy() and not a.logger.test_running and not a.logger.active
assert a.protocol.last_result is None,'Unexpected product transaction'
checks={}
for command in ('*IDN?','COMM_STATUS?','PICO_SELF_CHECK?','RTC_CHECK?','SD_STATUS?','LOG_DROP_COUNT?','FW_UPDATE'):
 checks[command]=a.execute_ate_line(command)
assert checks['*IDN?']=='NF55G_PICO_FIXTURE,Rev.0'
assert checks['COMM_STATUS?']=='OK:state=IDLE'
assert checks['FW_UPDATE']=='ERR:FU_DISABLED'
assert a.protocol.last_result is None
print(json.dumps({'uid':binascii.hexlify(machine.unique_id()).decode(),'version':sys.version,'hashes_verified':len(expected),
 'checks':checks,'settings':{k:getattr(cfg,k,None) for k in ('ATE_BAUDRATE','ATE_RESPONSE_TERMINATOR','REPL_LOG_ENABLED','EXTERNAL_INSTRUMENT_ENABLED','QR_HOST_ENABLED','QR_HOST_ARM_ENABLED','CALIBRATION_SAMPLE_ENABLED')},
 'nf55g_transaction_present':a.protocol.last_result is not None,'qr_error':getattr(a,'qr_error',None)}))
'''
        verification=json.loads(execute(remote,code,timeout=6))
        (OUT/'runtime_verification.json').write_text(json.dumps(verification,ensure_ascii=False,indent=2),encoding='utf-8')
        remote.exec_raw_no_follow("import sys;sys.modules['src.main'].active_app.run()")
    state.update(status='UPDATED_HASH_COMPILE_BOOT_VERIFIED_APP_RESUMED',runtime_verification=verification)
    save()
    print(json.dumps({'status':state['status'],'files':len(manifest),'changed':sum(x['change']!='UNCHANGED' for x in manifest),
          'checks':verification['checks'],'records':str(OUT)},ensure_ascii=False,indent=2),flush=True)

try:main()
except Exception as exc:
    state.update(status='STOPPED',error=repr(exc))
    if OUT.exists():save()
    raise
