"""Install the validated serial gate switch patch on the identified parent Pico."""
import hashlib,json
from pathlib import Path
from mpremote.transport_serial import SerialTransport
OUT=Path(__file__).resolve().parent
M=json.loads((OUT/'Candidate_Manifest_Rev0.json').read_text(encoding='utf8'))
UID=M['uid']
STAGE='/_fw_stage_serial_gate_off_20261201_rev0'
BACKUP='/_fw_before_serial_gate_off_20261201_rev0'
def sha(b):return hashlib.sha256(b).hexdigest()
def save(name,value):(OUT/name).write_text(json.dumps(value,indent=2),encoding='utf8')
assert not (OUT/'applied.json').exists(),'already applied'
assert 'Ran 656 tests' in (OUT/'Payload_Host_Mock_Test_Rev0.log').read_text(encoding='utf-8-sig')
assert (OUT/'Payload_Host_Mock_Test_Rev0.log').read_text(encoding='utf-8-sig').rstrip().endswith('OK')
t=SerialTransport(M['port'],timeout=2)
def execute(code):
    out,err=t.exec_raw(code,timeout=45)
    with (OUT/'operations.jsonl').open('a',encoding='utf8') as f:
        f.write(json.dumps({'phase':'apply','code':code,'stdout':out.decode('utf8','replace'),'stderr':err.decode('utf8','replace')},ensure_ascii=False)+'\n')
    if err:raise RuntimeError(err.decode('utf8','replace'))
    return out.decode()
HEADER='''import os,sys,machine,binascii,hashlib,json,gc
assert binascii.hexlify(machine.unique_id()).decode() == '''+repr(UID)+'''
app=getattr(sys.modules.get('src.main'),'active_app',None)
if app is not None:
 assert not app._comm_busy()
 assert not app.logger.active and not app.logger.test_running
 assert app.logger.sd_sink.file is None
 assert not app.logger.queue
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
 except OSError as e:
  if e.args[0]==2:return False
  raise
'''
try:
    t.enter_raw_repl(soft_reset=True)
    targets=M['targets']
    for path in targets:
        assert sha((OUT/'payload'/path.lstrip('/')).read_bytes())==M['candidate'][path]
    checks={p:M['before'][p] for p in targets+['/src/config.py','/main.py']}
    execute(HEADER+'\nexpected='+repr(checks)+'''
assert {p:digest(p) for p in expected}==expected
assert not exists('''+repr(STAGE)+''') and not exists('''+repr(BACKUP)+''')
v=os.statvfs('/')
assert v[0]*v[3] > '''+str(sum((OUT/'payload'/p.lstrip('/')).stat().st_size for p in targets)+8192)+'''
os.mkdir('''+repr(STAGE)+''')
os.mkdir('''+repr(BACKUP)+''')
print('IDENTITY_BASELINE_AND_FLASH_SPACE_VERIFIED')
''')
    for path in targets:
        stage=STAGE+'/'+path.rsplit('/',1)[1]
        t.fs_writefile(stage,(OUT/'payload'/path.lstrip('/')).read_bytes())
        execute(HEADER+'\ngc.collect()\nassert digest('+repr(stage)+')=='+repr(M['candidate'][path])+"\ncompile(open("+repr(stage)+",'rb').read(),"+repr(path)+",'exec')\ngc.collect()\nprint('STAGE_COMPILED_AND_HASHED')")
        print('STAGED '+path,flush=True)
    triples=[(p,STAGE+'/'+p.rsplit('/',1)[1],BACKUP+'/'+p.rsplit('/',1)[1]) for p in targets]
    swap=HEADER+'\nexpected='+repr(checks)+'\nassert {p:digest(p) for p in expected}==expected\ntriples='+repr(triples)+'\ncandidate='+repr(M['candidate'])+'''
moved=[]
try:
 for target,stage,backup in triples:
  os.rename(target,backup)
  moved.append((target,stage,backup))
  os.rename(stage,target)
 for target,expected in candidate.items():assert digest(target)==expected
 assert digest('/src/config.py')=='''+repr(M['candidate']['/src/config.py'])+'''
except Exception:
 for target,stage,backup in reversed(moved):
  if exists(target):os.rename(target,stage)
  os.rename(backup,target)
 raise
if hasattr(os,'sync'):os.sync()
print('TWO_FILE_SWAP_VERIFIED')
'''
    assert 'TWO_FILE_SWAP_VERIFIED' in execute(swap)
    verified={}
    for path in targets:
        data=t.fs_readfile(path)
        assert sha(data)==M['candidate'][path]
        dest=OUT/'readback'/path.lstrip('/')
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
        verified[path]=sha(data)
    assert sha(t.fs_readfile('/src/config.py'))==M['candidate']['/src/config.py']
    result={'status':'APPLIED_READBACK_VERIFIED','uid':UID,'port':M['port'],'hashes':verified,
            'config_sha256':M['candidate']['/src/config.py'],'device_backup':BACKUP,'reset_submitted':False,
            'sd_before_deploy':'See Before_Manifest_Rev0.json; no active test or open log'}
    save('applied.json',result)
    # Firmware installation includes restarting the parent to load the two changed modules together.
    t.exec_raw_no_follow('import machine; machine.reset()')
    result['status']='APPLIED_READBACK_VERIFIED_RESET_SUBMITTED'
    result['reset_submitted']=True
    save('applied.json',result)
    print('APPLIED_READBACK_VERIFIED; PARENT_RESET_SUBMITTED',flush=True)
finally:
    t.close()
