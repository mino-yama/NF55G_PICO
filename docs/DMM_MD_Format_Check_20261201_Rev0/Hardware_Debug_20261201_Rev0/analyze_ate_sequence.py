"""Analyze the observed ATE sequence from a frozen COM14 mirror, not from ATE source."""
import csv,json,hashlib
from pathlib import Path
from collections import Counter
from datetime import datetime
OUT=Path(__file__).resolve().parent
rows=[]
with (OUT/'snapshots/COM14_Snapshot_Rev0.csv').open(encoding='utf8',newline='') as f:
    for line,row in enumerate(csv.reader(f),1):
        if len(row)==14 and row[0]!='timestamp':rows.append((line,row))
trials=[];current=None;duplicate_boundaries=[];host_events=[]
for index,(line,row) in enumerate(rows):
    if row[1]=='FIXTURE' and row[4]=='TRIAL_START':
        current={'trial':row[13].split('=',1)[-1],'start':row[0],'pairs':[],'acquired':[],'errors':{},'explicit_test_end':False}
        trials.append(current)
    if current is None:continue
    if row[1]=='HOST' and row[4]=='RECOVERY':host_events.append({'trial':current['trial'],'time':row[0],'state':row[12],'line':line})
    if row[1]=='CAL' and row[4]=='ACQUIRED':current['acquired'].append({'timestamp':row[0],'line':line,'raw_hex':row[6],'detail':row[13]})
    if row[1]=='ATE' and row[2]=='RX' and row[4]=='REQUEST':
        command=row[13]
        nxt=rows[index+1][1] if index+1<len(rows) else None
        if command=='TEST_START' and nxt and nxt[1]=='FIXTURE' and nxt[4]=='TRIAL_END_REQUEST' and 'reason=NEXT_TEST_START' in nxt[13]:
            duplicate_boundaries.append({'line':line,'time':row[0],'old_trial':current['trial']});continue
        current['pairs'].append({'command':command,'rx_time':row[0],'rx_line':line,'response':None})
        if command=='TEST_END':current['explicit_test_end']=True
    if row[1]=='ATE' and row[2]=='TX' and row[4]=='RESULT':
        matches=[p for p in current['pairs'] if p['command']==row[13] and p['response'] is None]
        if matches:matches[0].update({'response':row[12],'tx_time':row[0],'tx_line':line})
summary=[]
for trial in trials:
    pairs=trial['pairs'];counts=Counter(p['response'] for p in pairs if (p['response'] or '').startswith('ERR:'))
    trial['errors']=dict(counts)
    qrscan=next((p for p in pairs if p['command'].startswith('QR_SCAN ')),None)
    qrget=next((p for p in pairs if p['command']=='QR_GET?'),None)
    qrwrite=next((p for p in pairs if p['command']=='QR_WRITE'),None)
    qr_delay=None
    if qrscan and qrget:
        qr_delay=(datetime.strptime(qrget['rx_time'],'%Y%m%d_%H%M%S')-datetime.strptime(qrscan['rx_time'],'%Y%m%d_%H%M%S')).total_seconds()
    measures=[p for p in pairs if p['command'].startswith('CAL_MEASURE_')]
    queries=[p for p in pairs if p['command'].startswith('CAL_MEASUREMENT_')]
    summary.append({'trial':trial['trial'],'start':trial['start'],'command_count':len(pairs),
      'errors':dict(counts),'qr_first_query_delay_seconds_approx':qr_delay,
      'qr_get':qrget['response'] if qrget else None,'qr_write':qrwrite['response'] if qrwrite else None,
      'measures':[{'command':p['command'],'response':p['response']} for p in measures],
      'queries':[{'command':p['command'],'response':p['response']} for p in queries],
      'explicit_test_end':trial['explicit_test_end']})
result={'snapshot_sha256':hashlib.sha256((OUT/'snapshots/COM14_Snapshot_Rev0.csv').read_bytes()).hexdigest(),
 'last_log_time':rows[-1][1][0], 'ate_source_available':False,'trials':trials,
 'summary':summary,'host_recovery':host_events,'duplicate_boundary_request_logs':duplicate_boundaries,
 'notes':['Device timestamps resolve to seconds; sub-second pacing cannot be assessed.',
 'Boundary TEST_START is logged before and after generation change; do not count it as two physical transmissions.',
 'Observed continuation after ERR does not establish the ATE internal branching or final product judgement.']}
(OUT/'ATE_Sequence_Evidence_Rev0.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
with (OUT/'ATE_Command_Response_Rev0.tsv').open('x',encoding='utf8',newline='') as f:
    writer=csv.writer(f,delimiter='\t');writer.writerow(['trial','rx_line','rx_time','command','tx_line','tx_time','response'])
    for trial in trials:
        for pair in trial['pairs']:writer.writerow([trial['trial'],pair['rx_line'],pair['rx_time'],pair['command'],pair.get('tx_line',''),pair.get('tx_time',''),pair['response']])
print(json.dumps({'last_log_time':result['last_log_time'],'summary':summary,'host_recovery':host_events,'boundary_duplicate_count':len(duplicate_boundaries)},indent=2,ensure_ascii=False))
