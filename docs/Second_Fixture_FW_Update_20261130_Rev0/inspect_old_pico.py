"""旧治具Picoを識別し、配置前のファイルと動作状態を読む。書込み・resetなし。"""
import json,time
from pathlib import Path
from mpremote.transport_serial import SerialTransport
out=Path(__file__).parent
remote=None;entered=False;record={};started=time.monotonic()
try:
    remote=SerialTransport('COM14',timeout=1)
    remote.enter_raw_repl(soft_reset=False);entered=True
    code='''import sys,os,machine,binascii,hashlib,json
uid=binascii.hexlify(machine.unique_id()).decode()
assert uid=='2d35a1e11ac125e3',uid
a=getattr(sys.modules.get('src.main'),'active_app',None)
files=[]
for folder in ('/','/src'):
 try:names=os.listdir(folder)
 except OSError:continue
 for name in sorted(names):
  path=folder.rstrip('/')+'/'+name
  st=os.stat(path)
  if st[0]&0x4000:continue
  if not path.endswith(('.py','.mpy')):continue
  h=hashlib.sha256()
  with open(path,'rb') as f:
   while True:
    b=f.read(512)
    if not b:break
    h.update(b)
  files.append({'path':path,'bytes':st[6],'sha256':binascii.hexlify(h.digest()).decode()})
print(json.dumps({'uid':uid,'version':sys.version,'uname':repr(os.uname()),'files':files,'root':os.listdir('/'),'app_present':a is not None,'test_running':a.logger.test_running if a else None,'logger_active':a.logger.active if a else None,'comm_busy':a._comm_busy() if a else None}))
'''
    stdout,stderr=remote.exec_raw(code,timeout=5)
    record.update(stdout=stdout.decode(),stderr=stderr.decode())
    assert not stderr,stderr
    record['inventory']=json.loads(stdout.decode().strip())
    for path,name in [('/main.py','before_root_main.py'),('/src/config.py','before_config.py'),('/src/main.py','before_src_main.py')]:
        (out/name).write_bytes(remote.fs_readfile(path))
    record['status']='IDENTITY_AND_FILES_READ_ONLY'
finally:
    try:
        if entered:
            remote.exec_raw_no_follow("import sys\na=getattr(sys.modules.get('src.main'),'active_app',None)\nif a is not None: a.run()")
    finally:
        if remote:remote.close()
        record['com14_seconds']=time.monotonic()-started
        (out/'inventory_before.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(record,ensure_ascii=False,indent=2))
