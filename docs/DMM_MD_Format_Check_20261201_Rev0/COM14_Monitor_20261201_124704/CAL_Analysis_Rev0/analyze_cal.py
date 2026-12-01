"""Analyze a frozen serial-log snapshot and reproduce only local fixture cache behavior."""
import csv,json,hashlib
from pathlib import Path
from collections import Counter
from src.main import FixtureApp
OUT=Path(__file__).resolve().parent
rows=[]
with (OUT/'Log_Snapshot.csv').open(encoding='utf8',newline='') as f:
    for number,row in enumerate(csv.reader(f),1):
        if len(row)==14 and row[0]!='timestamp':rows.append((number,row))
trial=None; events=[]; errors=Counter(); acquired=[]
for number,row in rows:
    if row[1]=='FIXTURE' and row[4]=='TRIAL_START':trial=row[13]
    if row[1]=='CAL' and row[4]=='ACQUIRED':
        detail=row[13].split(':')
        acquired.append({'trial':trial,'timestamp':row[0],'line':number,'raw_hex':row[6],
                         'measurement':detail[5],'unit':detail[6]})
    if row[1]=='ATE' and row[2]=='TX' and ('CAL_' in row[13] or 'AR_READ_' in row[13]):
        item={'line':number,'timestamp':row[0],'trial':trial,'command':row[13],'response':row[12]}
        events.append(item)
        if row[12].startswith('ERR:CAL'):errors[row[12]]+=1
reproduction=[]
for value in acquired:
    app=FixtureApp()
    assert app.execute_ate_line('TEST_START')=='OK'
    token=app.measurements.begin('BATT_CHG','A')
    assert app.measurements.complete(token,bytes.fromhex(value['raw_hex']),value['measurement'],value['unit'])
    before=app.measurements.get(token)
    wrong=app.execute_ate_line('CAL_MEASUREMENT_BATT_CHG_I? A')
    correct=app.execute_ate_line('CAL_MEASUREMENT_BATT_CHG? A')
    assert wrong=='ERR:CAL_MEASUREMENT_INVALID'
    assert app.measurements.get(token)==before
    assert app.execute_ate_line('CAL_WRITE_BATT_CHG A')=='ERR:CAL_WRITE_DISABLED'
    assert app.execute_ate_line('AR_READ_BATT_CHG A')=='ERR:CAL_READBACK_DISABLED'
    reproduction.append({'trial':value['trial'],'raw_ascii':bytes.fromhex(value['raw_hex']).decode(),
                         'wrong_query':wrong,'correct_query':correct,'cache_unchanged':True,
                         'write_enabled':app.calibration_write is not None})
result={'scope':'Frozen complete-line snapshot; no COM access or device commands',
        'snapshot_sha256':hashlib.sha256((OUT/'Log_Snapshot.csv').read_bytes()).hexdigest(),
        'complete_rows':len(rows),'last_timestamp':rows[-1][1][0] if rows else None,
        'error_counts':dict(errors),'cal_ate_responses':events,'acquired':acquired,
        'offline_reproduction':reproduction}
(OUT/'Evidence_Rev0.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
print(json.dumps(result,indent=2,ensure_ascii=False))
