"""実CSVのAD/AR/ATE照合。原本・FW不変更、実機接続なし。"""
import csv,hashlib,io,json,re,struct,sys,unittest
from pathlib import Path
from decimal import Decimal
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[2]
sys.path.insert(0,str(ROOT))
from src.frame import parse_frame,FrameError
from src.nf55_decode import decode_ar,decode_d5
from src.calibration_write import encode_ad_value,ar_reference_reply
from src.calibration_measurement import CalibrationMeasurements
from src.calibration_acquisition import Meter7355Voltage,measurement_reply
from src import config
ROWS=list(csv.DictReader(io.StringIO((OUT/'20261202_113256_T001569.csv').read_text(encoding='utf-8-sig'))))
GROUPS=[]
for line,row in enumerate(ROWS,2):
 r=dict(row,line=line)
 if r['category']=='ATE' and r['direction']=='RX' and r['event']=='REQUEST':
  GROUPS.append({'command':r['detail'],'request_line':line,'time':r['timestamp'],'rows':[]})
 if GROUPS:GROUPS[-1]['rows'].append(r)
def tick(r):
 m=re.search(r'ticks_ms=(\d+)',r['detail']);return int(m.group(1)) if m else None
def parsed(raw):
 try:return parse_frame(raw)
 except FrameError:return None
points=[];bykey={};arsets=[]
for g in GROUPS:
 cmd=g['command'];ats=[r for r in g['rows'] if r['category']=='ATE' and r['direction']=='TX' and r['detail']==cmd]
 g['ate_results']=[{'line':r['line'],'result':r['result']} for r in ats]
 if cmd.startswith('CAL_MEASURE_'):
  target=cmd.split()[0][len('CAL_MEASURE_'):];point=cmd.split()[1];key=(target,point)
  acquired=next(r for r in g['rows'] if r['category']=='CAL' and r['event']=='ACQUIRED')
  raw=bytes.fromhex(acquired['raw_hex'])
  p={'target':target,'point':point,'dmm_raw_ascii':raw.decode(),'measure_reply':ats[-1]['result'],'measure_line':ats[-1]['line'],'dmm_line':acquired['line']}
  points.append(p);bykey[key]=p
 elif cmd.startswith('CAL_MEASUREMENT_'):
  target=cmd.split()[0][len('CAL_MEASUREMENT_'):-1];point=cmd.split()[1]
  if (target,point) in bykey:bykey[(target,point)].update(query_reply=ats[-1]['result'],query_line=ats[-1]['line'])
 elif cmd.startswith('CAL_WRITE_'):
  target=cmd.split()[0][len('CAL_WRITE_'):];point=cmd.split()[1];p=bykey[(target,point)]
  p.update(write_reply=ats[-1]['result'],write_line=ats[-1]['line'])
  sent=[r for r in g['rows'] if r['category']=='NF55' and r['direction']=='TX' and r['raw_hex'].startswith('024144')]
  p['ad_request_count']=len(sent)
  if sent:
   tx=sent[0];f=parse_frame(bytes.fromhex(tx['raw_hex']),expected_cmd='AD',expected_length=10)
   rx=next(r for r in g['rows'] if r['category']=='NF55' and r['direction']=='RX' and r['raw_hex'].startswith('024144'))
   rf=parse_frame(bytes.fromhex(rx['raw_hex']),expected_cmd='AD',expected_length=16)
   p.update(ad_request_line=tx['line'],ad_request_raw_hex=tx['raw_hex'],ad_request_data=f.data.decode(),
      input_hex=f.data[2:].decode(),input_float32=struct.unpack('>f',bytes.fromhex(f.data[2:].decode()))[0],
      ad_response_line=rx['line'],ad_response_raw_hex=rx['raw_hex'],adc=int(rf.data[2:8],16),
      calc_hex=rf.data[8:].decode(),calc_float32=struct.unpack('>f',bytes.fromhex(rf.data[8:].decode()))[0],
      calc_ate_ascii_hex=rf.data[8:].hex().upper(),ad_bcc_verified=True)
 elif cmd.startswith('AR_READ_'):
  target=cmd.split()[0][len('AR_READ_'):];point=cmd.split()[1];p=bykey[(target,point)]
  p.update(ar_reply=ats[-1]['result'],ar_result_line=ats[-1]['line'])
  tx=next(r for r in g['rows'] if r['category']=='NF55' and r['direction']=='TX' and r['raw_hex'].startswith('024152'))
  tx_ticks=tick(tx);ack=next(r for r in g['rows'] if r['category']=='NF55' and r['direction']=='RX' and r['raw_hex']=='06')
  captures=[]
  for r in g['rows']:
   if r['category']!='NF55' or r['direction']!='RX' or not r['raw_hex'].startswith('024152'):continue
   raw=bytes.fromhex(r['raw_hex']);f=parsed(raw);entry={'line':r['line'],'bytes':len(raw),'raw_hex':r['raw_hex'],
     'ticks_ms':tick(r),'after_tx_ms':tick(r)-tx_ticks,'after_ack_ms':tick(r)-tick(ack),'complete_bcc_valid':bool(f)}
   if f:
    assert f.cmd=='AR' and len(f.data)==140
    d=decode_ar(f.data);prefix='AR_'+target+'_'+point
    entry.update(adc=d[prefix+'_ADC'],ref_hex=d[prefix+'_REF_RAW'],ref_integer=int(d[prefix+'_REF_RAW'],16))
    if 'ar_ref_hex' not in p:p.update(ar_ref_hex=entry['ref_hex'],ar_ref_integer=entry['ref_integer'],ar_adc=entry['adc'])
   captures.append(entry)
  cal=next(r for r in g['rows'] if r['category']=='CAL' and r['event']=='AR_READ')
  item={'target':target,'point':point,'tx_line':tx['line'],'tx_ticks':tx_ticks,'ack_line':ack['line'],
    'ack_ticks':tick(ack),'ack_after_tx_ms':tick(ack)-tx_ticks,'result':ats[-1]['result'],'result_line':ats[-1]['line'],
    'cal_detail':cal['detail'],'captures':captures}
  arsets.append(item);p['ar_capture_count']=len(captures)
  p['ar_ref_is_late_only']=ats[-1]['result'].startswith('ERR:')

class CSVChecks(unittest.TestCase):
 def test_all_six_dmm_values_reproduce_measurement_and_query(self):
  self.assertEqual(len(points),6)
  for p in points:
   raw=p['dmm_raw_ascii'].encode();text,unit=Meter7355Voltage.decode(raw,p['target'])
   m=CalibrationMeasurements();m.start_trial();t=m.begin(p['target'],p['point']);m.complete(t,raw,text,unit)
   self.assertEqual(measurement_reply(m,t),p['measure_reply'])
   self.assertEqual(p['measure_reply'],p['query_reply'])
 def test_five_ad_writes_have_unscaled_value_and_valid_bcc(self):
  sent=[p for p in points if p['ad_request_count']]
  self.assertEqual(len(sent),5)
  for p in sent:
   self.assertTrue(p['ad_bcc_verified'])
   self.assertEqual(encode_ad_value(p['measure_reply']).hex().upper(),p['input_hex'])
 def test_ad_calc_bytes_survive_in_ate_reply(self):
  for p in points:
   if p['ad_request_count']:self.assertTrue(p['write_reply'].endswith(':'+p['calc_ate_ascii_hex']))
 def test_ar_success_matches_received_integer_and_timeout_is_not_replaced(self):
  for p in points:
   if p['ar_reply'].startswith('ERR:'):
    self.assertTrue(p['ar_ref_is_late_only']);self.assertEqual(p['ar_reply'],'ERR:AR_READ_TIMEOUT')
   else:self.assertEqual(ar_reference_reply(p['ar_ref_hex']),p['ar_reply'])
 def test_dischg_b_rejected_before_ad(self):
  p=bykey[('DISCHG_I','B')]
  self.assertEqual(p['measure_reply'],'0.4050');self.assertEqual(p['write_reply'],'ERR:CAL_WRITE_RANGE');self.assertEqual(p['ad_request_count'],0)
 def test_timeout_frames_first_complete_observed_after_configured_deadline(self):
  for a in arsets:
   if a['result'].startswith('ERR:'):
    good=[c for c in a['captures'] if c['complete_bcc_valid']]
    self.assertTrue(good);self.assertGreater(good[0]['after_ack_ms'],config.T2_AR_MS)

result={'points':points,'ar_transactions':arsets,'csv_rows':len(ROWS),'ate_requests':len(GROUPS),
 'transaction_errors':[dict(line=i,result=r['result'],detail=r['detail']) for i,r in enumerate(ROWS,2) if r['result'].startswith('ERR:')],
 'note':'ATE TX is the Pico logical response log; no proof of reception by physical ATE. Late AR frames are kept separate from accepted replies.'}
(OUT/'Analysis_Rev0.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
with (OUT/'Verification_Rev0.log').open('w',encoding='utf-8') as log:
 checked=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(CSVChecks))
print(json.dumps({'points':[{k:p.get(k) for k in ('target','point','measure_reply','write_reply','calc_float32','ar_reply','ar_ref_hex','ar_ref_is_late_only')} for p in points],'checks':checked.testsRun,'passed':checked.wasSuccessful()},ensure_ascii=False,indent=2))
if not checked.wasSuccessful():raise SystemExit(1)
