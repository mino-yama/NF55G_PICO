"""停止試行の重複を削除せず、原文と厳密照合の不一致を別Manifestへ記録する。"""
import csv,hashlib,json,sys
from pathlib import Path
import serial
repo=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico')
run=repo/'docs/Integration_Sequence/V2/runs/run_20261129_103458_754546'
out=run/'cumulative_sd_export_20261129_105419'
m=json.loads((out/'manifest.json').read_text(encoding='utf-8'))
assert m['completed_sets']==17 and m['error']=="AssertionError('Interrupted trial PC prefix differs')"
for item in m['inventory']['files']:
    raw=(out/'csv'/Path(item['path']).name).read_bytes()
    assert len(raw)==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256']
file=next((out/'csv').glob('*T001435.csv'))
records=list(csv.DictReader(file.open(encoding='utf-8')))
ate=[r for r in records if r['category']=='ATE' and r['event']=='RESULT']
observed=[(r['detail'],r['result']) for r in ate]
rows=[json.loads(s) for s in (run/'ate.jsonl').read_text(encoding='utf-8').splitlines()]
expected=[(r['command'],r['reply']) for r in rows if r['set']==3 and 'reply' in r]
assert observed[320]==observed[321]==('BATT_LOW_THD?','50')
assert observed[:321]+observed[322:len(expected)+1]==expected
extra=observed[len(expected)+1:]
closure=json.loads((run/'timeout_recovery_20261129/closure.json').read_text(encoding='utf-8'))
before_end=[]
for e in closure['events']:
    if e['command']=='TEST_END':break
    before_end.append((e['command'],e['reply']))
assert extra==[('RETRY_COUNT?','OK:cmd=0,rsp=0')]+before_end
failed=next(dict(x) for x in m['inventory']['files'] if x['number']==1435)
failed.update(role='ATE_TIMEOUT_AND_DUPLICATE_SD_RESULT_NOT_COUNTED',data_rows=len(records),
    mismatch_index_zero_based=321,duplicate_command='BATT_LOW_THD?',duplicate_result='50',
    duplicate_full_csv_records_equal=ate[320]==ate[321],duplicate_records=[ate[320],ate[321]],
    pc_successful_results=330,alignment='330_PC_RESULTS_ALIGN_AFTER_EXPLICITLY_ACCOUNTING_FOR_ONE_EXTRA_SD_RESULT',
    extra_sd_ate_results_detail=extra,
    note='No original records removed or rewritten. Strict prefix comparison failed; original manifest retained.')
audit={'status':'17_NORMAL_SETS_MATCHED_FAILED_TRIAL_SD_DUPLICATE_RECORDED','completed_sets':17,
    'original_manifest':'manifest.json','files':m['files']+[failed],'inventory':m['inventory'],
    'sha256_verified_files':20,'test_resumed':False}
sys.path.insert(0,str(repo/'scripts'))
from run_integration_sequence_v2 import PacedLink
from run_integration_endurance_20261128 import AteLink,decode_meter
checks=[]
try:
    with serial.Serial('COM7',57600,timeout=.05,write_timeout=1) as port:
        assert not port.read(4096)
        link=PacedLink(AteLink(port),.1)
        for cmd,expected in [('*IDN?','NF55G_PICO_FIXTURE,Rev.0'),('COMM_STATUS?','OK:state=IDLE'),('PICO_SELF_CHECK?',None),('SD_STATUS?','OK'),('LOG_DROP_COUNT?','9'),('HOST_INFO? METER',None),('EXT_QUERY 2500 F?',None)]:
            e={'command':cmd};checks.append(e)
            reply=link.exchange(cmd,e);e['reply']=reply
            assert not reply.startswith(('ERR:','NG'))
            if expected is not None:assert reply==expected
            if cmd=='PICO_SELF_CHECK?':assert 'TEST_LOGGER=OK;TEST_LOG_DROP=OK' in reply
            if cmd=='HOST_INFO? METER':assert reply.startswith('OK:HOST_INFO:73AD3A60D10514E9:') and reply.endswith(':READY')
            if cmd.endswith(' F?'):assert decode_meter(reply)=='F01'
    audit['postcheck']='OK'
except Exception as exc:audit['postcheck']=repr(exc)
(out/'postcheck.json').open('x',encoding='utf-8').write(json.dumps(checks,ensure_ascii=False,indent=2))
(out/'audit_manifest_Rev1.json').open('x',encoding='utf-8').write(json.dumps(audit,ensure_ascii=False,indent=2))
print(json.dumps({'status':audit['status'],'postcheck':audit['postcheck'],'duplicate_full_csv_records_equal':failed['duplicate_full_csv_records_equal'],'duplicate_records':failed['duplicate_records']},ensure_ascii=False,indent=2))
raise SystemExit(0 if audit['postcheck']=='OK' else 1)
