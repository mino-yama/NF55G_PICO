"""Read and back up the connected Pico before deployment; never write to device."""
import hashlib
import json
from pathlib import Path
from mpremote.transport_serial import SerialTransport

OUT = Path(__file__).parent
PORT = "COM6"
UID = "69f7d45962cfdfad"
HEADER = """import os,sys,machine,binascii,hashlib,json
uid=binascii.hexlify(machine.unique_id()).decode()
assert uid=='69f7d45962cfdfad',uid
appmod=sys.modules.get('src.main')
app=getattr(appmod,'active_app',None) if appmod else None
cfg=sys.modules.get('src.config')
settings={}
if cfg:
 for name in dir(cfg):
  if name.isupper():
   value=getattr(cfg,name)
   if isinstance(value,(str,int,float,bool,tuple,list,dict)) or value is None:
    settings[name]=value
state={
 'app_present':app is not None,
 'test_running':app.logger.test_running if app else None,
 'logger_active':app.logger.active if app else None,
 'logger_status':app.logger.status() if app else None,
 'logger_queue':len(app.logger.queue) if app else None,
 'comm_busy':app._comm_busy() if app else None,
 'ate_pending':len(app.server.pending) if app and app.server else None,
 'ate_tx':len(app.server.tx) if app and app.server else None,
}
files=[]
for folder in ('/','/src'):
 for name in sorted(os.listdir(folder)):
  path=folder.rstrip('/')+'/'+name
  try:st=os.stat(path)
  except OSError:continue
  if st[0]&0x4000 or not path.endswith(('.py','.mpy')):continue
  h=hashlib.sha256()
  with open(path,'rb') as f:
   while True:
    chunk=f.read(512)
    if not chunk:break
    h.update(chunk)
  files.append({'path':path,'bytes':st[6],'sha256':binascii.hexlify(h.digest()).decode()})
print(json.dumps({'uid':uid,'version':sys.version,'uname':repr(os.uname()),'settings':settings,'runtime':state,'files':files,'root':os.listdir('/')}))
"""

remote = SerialTransport(PORT, timeout=1)
entered = False
try:
    remote.enter_raw_repl(soft_reset=False)
    entered = True
    stdout, stderr = remote.exec_raw(HEADER, timeout=8)
    if stderr:
        raise RuntimeError(stderr.decode("utf-8", "replace"))
    info = json.loads(stdout.decode().strip())
    if info["uid"] != UID:
        raise RuntimeError("Unexpected Pico UID: " + info["uid"])
    runtime = info["runtime"]
    if not runtime["app_present"] or runtime["test_running"] or runtime["logger_active"] or runtime["comm_busy"]:
        raise RuntimeError("Pico is not idle: " + json.dumps(runtime))
    backup = OUT / "backup"
    backup.mkdir(exist_ok=False)
    for item in info["files"]:
        data = remote.fs_readfile(item["path"])
        digest = hashlib.sha256(data).hexdigest()
        if len(data) != item["bytes"] or digest != item["sha256"]:
            raise RuntimeError("Readback changed: " + item["path"])
        destination = backup / item["path"].lstrip("/")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
    (OUT / "inventory_before.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "settings_before.json").write_text(json.dumps(info["settings"], ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"status": "READ_AND_BACKUP_OK", "uid": UID, "files": len(info["files"]), "runtime": runtime, "settings": info["settings"]}, ensure_ascii=False, indent=2))
finally:
    if entered:
        try:
            remote.exec_raw_no_follow("import sys\nm=sys.modules.get('src.main')\na=getattr(m,'active_app',None) if m else None\nif a is not None:a.run()")
        except Exception:
            pass
    remote.close()
