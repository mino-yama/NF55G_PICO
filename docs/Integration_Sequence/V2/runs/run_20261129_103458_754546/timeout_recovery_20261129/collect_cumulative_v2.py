"""15セット＋追加5セットのSD原文を回収し、PCログと厳密照合する。"""
import csv,datetime as dt,hashlib,io,json,sys
from collections import Counter
from pathlib import Path
from mpremote.transport_serial import SerialTransport
import serial

repo=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico')
root=repo/'docs/Integration_Sequence/V2/runs'
old=root/'run_20261128_235552_837263'
new=root/'run_20261129_103458_754546'
result=json.loads((new/'result.json').read_text(encoding='utf-8'))
assert result['status']=='STOPPED' and result['completed_sets']==2 and result['stopped_set']==3
oldrows=[json.loads(line) for line in (old/'pc_restart_recovery_20261129/derived_valid_ate.jsonl').read_text(encoding='utf-8').splitlines()]
newrows=[json.loads(line) for line in (new/'ate.jsonl').read_text(encoding='utf-8').splitlines()]
out=new/dt.datetime.now().strftime('cumulative_sd_export_%Y%m%d_%H%M%S')
out.mkdir();(out/'csv').mkdir()
summary={'status':'STOPPED','completed_sets':0,'files':[],'original_run':str(old),'additional_run':str(new)}
remote=None;entered=False
try:
    remote=SerialTransport('COM6',timeout=2)
    remote.enter_raw_repl(soft_reset=False);entered=True
    code='''import sys,os,json,binascii,machine,hashlib
assert binascii.hexlify(machine.unique_id()).decode()=='69f7d45962cfdfad'
a=sys.modules['src.main'].active_app
assert not a.logger.active and not a.logger.test_running and not a._comm_busy()
assert not a.logger.recovery_pending and a.logger.sd_status=='OK'
last=int(a.logger.last_test_id[1:])
files=[]
for bank in ('BANK_A','BANK_B'):
 folder=a.logger.sd_sink.root+'/'+bank
 for name in os.listdir(folder):
  tail=name.rsplit('_',1)[-1]
  if not(tail.startswith('T') and tail.endswith('.csv') and tail[1:-4].isdigit()):continue
  n=int(tail[1:-4])
  if not 1415<=n<=last:continue
  path=folder+'/'+name;h=hashlib.sha256()
  with open(path,'rb') as f:
   while True:
    b=f.read(1024)
    if not b:break
    h.update(b)
  files.append({'number':n,'path':path,'bytes':os.stat(path)[6],'sha256':binascii.hexlify(h.digest()).decode()})
print(json.dumps({'last':last,'files':files,'drop_count':a.logger.drop_count,'last_test_drop':a.logger.last_test_drop_count,'last_test_sd':a.logger.last_test_sd_status}))
'''
    stdout,stderr=remote.exec_raw(code,timeout=180)
    (out/'inventory_raw.log').write_bytes(stdout+b'\nSTDERR\n'+stderr)
    assert not stderr,stderr
    inventory=json.loads(stdout.decode().strip());summary['inventory']=inventory
    last=inventory['last'];newfirst=last-2
    assert newfirst>1431
    files=sorted(inventory['files'],key=lambda x:x['number'])
    assert len({f['number'] for f in files})==len(files)
    required=set(range(1415,1431))|set(range(newfirst,last+1))
    assert required<={f['number'] for f in files}
    for i,item in enumerate(files,1):
        raw=remote.fs_readfile(item['path'])
        assert len(raw)==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256']
        (out/'csv'/Path(item['path']).name).open('xb').write(raw)
        reader=csv.DictReader(io.StringIO(raw.decode('utf-8')));records=list(reader)
        assert len(reader.fieldnames)==14
        assert all(None not in r and all(v is not None for v in r.values()) for r in records)
        n=item['number'];tid=f'T{n:06d}'
        assert any(r['event']=='TRIAL_START' and r['detail']=='trial_id='+tid for r in records)
        assert any(r['event']=='TRIAL_END_REQUEST' and r['detail']==f'trial_id={tid};reason=TEST_END' for r in records)
        observed=[(r['detail'],r['result']) for r in records if r['category']=='ATE' and r['event']=='RESULT']
        if 1415<=n<=1429 or newfirst<=n<last:
            rows,index=(oldrows,n-1414) if n<=1429 else (newrows,n-newfirst+1)
            expected=[]
            for row in rows:
                if row['set']!=index:continue
                if row['command']=='TEST_END' and row.get('reply')=='OK':break
                expected.append((row['command'],row['reply']))
            assert observed==expected,f'{tid} ATE sequence mismatch: {len(observed)} vs {len(expected)}'
            item.update(role='COMPLETED_INTEGRATION_SET',ate_results_verified=len(expected))
            summary['completed_sets']+=1
        elif n==1430 or n==last:
            expected=[(r['command'],r['reply']) for r in (oldrows if n==1430 else newrows) if r['set']==(16 if n==1430 else 3) and 'reply' in r]
            assert observed[:len(expected)]==expected,'Interrupted trial PC prefix differs'
            item.update(role='PC_RESTART_INTERRUPTED_NOT_COUNTED' if n==1430 else 'ATE_TIMEOUT_STOPPED_NOT_COUNTED',pc_prefix_verified=len(expected),extra_sd_ate_results=len(observed)-len(expected))
            if n==last:
                item['extra_sd_ate_results_detail']=observed[len(expected):]
        else:item['role']='LOCAL_LOGGER_VERIFICATION_OR_FAILED_START_NOT_COUNTED'
        item['data_rows']=len(records);summary['files'].append(item)
        print(f'SD {i}/{len(files)} {tid}: SHA-256 verified; {item["role"]}',flush=True)
    assert summary['completed_sets']==17
    summary['status']='17_CUMULATIVE_SETS_SD_AND_PC_MATCHED'
except Exception as exc:summary['error']=repr(exc)
finally:
    try:
        if entered:
            remote.exec_raw_no_follow("import sys;sys.modules['src.main'].active_app.run()")
            summary['app_resume_submitted']=True
    except Exception as exc:summary.update(status='STOPPED',resume_error=repr(exc))
    finally:
        if remote:remote.close()
        (out/'manifest.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')

if summary['status']=='17_CUMULATIVE_SETS_SD_AND_PC_MATCHED':
    sys.path.insert(0,str(repo/'scripts'))
    from run_integration_sequence_v2 import PacedLink
    from run_integration_endurance_20261128 import AteLink,decode_meter
    checks=[]
    try:
        with serial.Serial('COM7',57600,timeout=.05,write_timeout=1) as port:
            assert not port.read(4096)
            link=PacedLink(AteLink(port),.1)
            for cmd,expected in [('*IDN?','NF55G_PICO_FIXTURE,Rev.0'),('COMM_STATUS?','OK:state=IDLE'),('PICO_SELF_CHECK?',None),('SD_STATUS?','OK'),('LOG_DROP_COUNT?',str(inventory['drop_count'])),('HOST_INFO? METER',None),('EXT_QUERY 2500 F?',None)]:
                event={'command':cmd};checks.append(event)
                reply=link.exchange(cmd,event);event['reply']=reply
                assert not reply.startswith(('ERR:','NG'))
                if expected is not None:assert reply==expected
                if cmd=='PICO_SELF_CHECK?':assert 'TEST_LOGGER=OK;TEST_LOG_DROP=OK' in reply
                if cmd=='HOST_INFO? METER':assert reply.startswith('OK:HOST_INFO:73AD3A60D10514E9:') and reply.endswith(':READY')
                if cmd.endswith(' F?'):assert decode_meter(reply)=='F01'
        summary['postcheck']='OK'
    except Exception as exc:summary.update(status='STOPPED',postcheck=repr(exc))
    (out/'postcheck.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf-8')
    (out/'manifest.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'status':summary['status'],'completed_sets':summary['completed_sets'],'output':str(out)},ensure_ascii=False),flush=True)
raise SystemExit(0 if summary['status']=='17_CUMULATIVE_SETS_SD_AND_PC_MATCHED' and summary.get('postcheck')=='OK' else 1)
