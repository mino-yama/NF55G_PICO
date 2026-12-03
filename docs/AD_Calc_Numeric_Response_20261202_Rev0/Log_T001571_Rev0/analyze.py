"""T001571の新AD数値返却・AR実データ・タイムアウト・最新測定値を照合。"""
import csv,io,json,re,sys,unittest
from decimal import Decimal
from pathlib import Path
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[2];sys.path.insert(0,str(ROOT))
from src.frame import parse_frame,FrameError
from src.nf55_decode import decode_ar
from src.calibration_write import ad_calculated_reply,ar_reference_reply,encode_ad_value
from src.calibration_acquisition import Meter7355Voltage,measurement_reply
from src.calibration_measurement import CalibrationMeasurements
from src.calibration_guard import check_value
from src import config
rows=list(csv.DictReader(io.StringIO((OUT/'20261202_131051_T001571.csv').read_text(encoding='utf-8-sig'))))
groups=[];samples=[];latest={};writes=[];ars=[]
for line,row in enumerate(rows,2):
 r=dict(row,line=line)
 if r['category']=='ATE' and r['direction']=='RX' and r['event']=='REQUEST':groups.append({'command':r['detail'],'time':r['timestamp'],'request_line':line,'rows':[]})
 if groups:groups[-1]['rows'].append(r)
def tick(r):
 m=re.search(r'ticks_ms=(\d+)',r['detail']);return int(m.group(1)) if m else None
for g in groups:
 cmd=g['command'];parts=cmd.split();head=parts[0]
 results=[r for r in g['rows'] if r['category']=='ATE' and r['direction']=='TX' and r['detail']==cmd]
 g['results']=[{'line':r['line'],'result':r['result']} for r in results]
 if head.startswith('CAL_MEASURE_'):
  a=next(r for r in g['rows'] if r['category']=='CAL' and r['event']=='ACQUIRED')
  sample={'target':head[len('CAL_MEASURE_'):],'point':parts[1],'time':g['time'],'line':a['line'],
     'raw':bytes.fromhex(a['raw_hex']).decode(),'reply':results[-1]['result'],'reply_line':results[-1]['line'],'detail':a['detail']}
  samples.append(sample);latest[(sample['target'],sample['point'])]=sample
 elif head.startswith('CAL_WRITE_'):
  target=head[len('CAL_WRITE_'):];point=parts[1];p={'target':target,'point':point,'time':g['time'],
     'command':cmd,'line':results[-1]['line'],'reply':results[-1]['result'],'latest_measurement':latest[(target,point)]}
  frames=[r for r in g['rows'] if r['category']=='NF55' and r['direction']=='TX' and r['raw_hex'].startswith('024144')]
  p['ad_tx_count']=len(frames)
  if frames:
   tx=parse_frame(bytes.fromhex(frames[0]['raw_hex']),expected_cmd='AD',expected_length=10)
   cal=next(r for r in g['rows'] if r['category']=='CAL' and r['event']=='WRITE')
   frame=parse_frame(bytes.fromhex(cal['raw_hex']),expected_cmd='AD',expected_length=16)
   p.update(ad_tx_line=frames[0]['line'],value8=tx.data[2:].decode(),ad_response_line=cal['line'],adc=int(frame.data[2:8],16),
      calc_hex=frame.data[8:].decode(),exact_calc=ad_calculated_reply(frame.data[8:]),raw_response_hex=cal['raw_hex'])
  writes.append(p)
 elif head.startswith('AR_READ_'):
  target=head[len('AR_READ_'):];point=parts[1]
  tx=next(r for r in g['rows'] if r['category']=='NF55' and r['direction']=='TX' and r['raw_hex'].startswith('024152'))
  cal=next(r for r in g['rows'] if r['category']=='CAL' and r['event']=='AR_READ')
  a={'target':target,'point':point,'time':g['time'],'command':cmd,'request_line':g['request_line'],
    'tx_line':tx['line'],'tx_tick':tick(tx),'result_line':results[-1]['line'],'reply':results[-1]['result'],'cal_detail':cal['detail']}
  acks=[r for r in g['rows'] if r['category']=='NF55' and r['direction']=='RX' and r['raw_hex']=='06']
  a['ack_observed']=bool(acks)
  if acks:a.update(ack_line=acks[0]['line'],ack_tick=tick(acks[0]),ack_delay_ms=tick(acks[0])-tick(tx))
  captures=[]
  for r in g['rows']:
   if r['category']!='NF55' or r['direction']!='RX' or not r['raw_hex'].startswith('024152'):continue
   raw=bytes.fromhex(r['raw_hex']);c={'line':r['line'],'bytes':len(raw),'after_tx_ms':tick(r)-tick(tx),'raw_hex':r['raw_hex']}
   if acks:c['after_ack_ms']=tick(r)-tick(acks[0])
   try:
    f=parse_frame(raw,expected_cmd='AR',expected_length=140);d=decode_ar(f.data)
    c.update(complete_bcc_valid=True,selected_adc=d['AR_'+target+'_'+point+'_ADC'],selected_ref=d['AR_'+target+'_'+point+'_REF_RAW'])
   except FrameError:c['complete_bcc_valid']=False
   captures.append(c)
  a['captures']=captures
  if not a['reply'].startswith('ERR:'):
   f=parse_frame(bytes.fromhex(cal['raw_hex']),expected_cmd='AR',expected_length=140);d=decode_ar(f.data)
   a.update(selected_adc=d['AR_'+target+'_'+point+'_ADC'],selected_ref=d['AR_'+target+'_'+point+'_REF_RAW'],
     accepted_frame_hex=cal['raw_hex'],all_ar_fields=d)
  ars.append(a)
class LogChecks(unittest.TestCase):
 def test_numeric_ad_firmware_is_observed_in_all_four_writes(self):
  self.assertEqual(len([w for w in writes if w['ad_tx_count']]),4)
  for w in writes:
   if w['ad_tx_count']:
    self.assertEqual(w['reply'],w['exact_calc']);self.assertNotIn('OK:',w['reply'])
    self.assertEqual(encode_ad_value(w['latest_measurement']['reply']).hex().upper(),w['value8'])
 def test_ar_success_equals_selected_received_ref_without_calc_substitution(self):
  ok=[a for a in ars if not a['reply'].startswith('ERR:')]
  self.assertEqual(len(ok),5)
  for a in ok:self.assertEqual(a['reply'],ar_reference_reply(a['selected_ref']))
 def test_two_ar_timeouts_are_kept_as_errors(self):
  bad=[a for a in ars if a['reply'].startswith('ERR:')]
  self.assertEqual(len(bad),2)
  self.assertTrue(all(a['reply']=='ERR:AR_READ_TIMEOUT' for a in bad))
  self.assertTrue(bad[0]['ack_observed']);self.assertFalse(bad[1]['ack_observed'])
 def test_latest_dischg_a_measurement_is_used_instead_of_older_good_value(self):
  values=[s['reply'] for s in samples if s['target']=='DISCHG_I' and s['point']=='A']
  self.assertEqual(values,['46.0528','0.0231','0.0040'])
  w=next(w for w in writes if w['target']=='DISCHG_I' and w['point']=='A')
  self.assertEqual(w['latest_measurement']['reply'],'0.0040');self.assertEqual(w['reply'],'ERR:CAL_WRITE_RANGE');self.assertEqual(w['ad_tx_count'],0)
 def test_both_dischg_writes_are_rejected_by_current_ranges(self):
  for w in writes:
   if w['target']=='DISCHG_I':
    text=w['latest_measurement']['reply'];self.assertEqual(check_value(w['target'],w['point'],text,encode_ad_value(text)),'RANGE')
    self.assertEqual(w['ad_tx_count'],0);self.assertEqual(w['reply'],'ERR:CAL_WRITE_RANGE')
 def test_all_eight_measurements_keep_original_decimal_digits(self):
  self.assertEqual(len(samples),8)
  for s in samples:
   raw=s['raw'].encode();text,unit=Meter7355Voltage.decode(raw,s['target'])
   m=CalibrationMeasurements();m.start_trial();t=m.begin(s['target'],s['point']);m.complete(t,raw,text,unit)
   self.assertEqual(measurement_reply(m,t),s['reply'])
result={'rows':len(rows),'samples':samples,'writes':writes,'ar':ars,'ate_requests':len(groups),'config_t1_ack_ms':config.T1_ACK_TIMEOUT_MS,'config_t2_ar_ms':config.T2_AR_MS,
 'scope':'Offline analysis; ATE TX rows represent Pico logical send, not independent evidence of physical ATE reception.'}
(OUT/'Analysis_Rev0.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
with (OUT/'Verification_Rev0.log').open('w',encoding='utf-8') as log:
 tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(LogChecks))
print(json.dumps({'rows':len(rows),'writes':[{k:w.get(k) for k in ('target','point','reply','calc_hex','line')} for w in writes],
 'ar':[{k:v for k,v in a.items() if k not in ('captures','all_ar_fields','accepted_frame_hex')}|{'captures':[{k:v for k,v in c.items() if k!='raw_hex'} for c in a['captures']]} for a in ars],
 'checks':tests.testsRun,'passed':tests.wasSuccessful()},ensure_ascii=False,indent=2))
if not tests.wasSuccessful():raise SystemExit(1)
