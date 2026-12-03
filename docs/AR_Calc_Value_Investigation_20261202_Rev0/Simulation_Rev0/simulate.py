"""疑似DMM→現行Pico共通処理→Mock NF55G→ATE実バイト列のオフライン試験。"""
import csv,hashlib,json,struct,sys,unittest
from decimal import Decimal
from pathlib import Path
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[2]
sys.path.insert(0,str(ROOT))
from src.main import FixtureApp
from src.mock_nf55g import FakeClock,MockUART,MockNF55GScenario,ScenarioStep
from src.frame import build_frame,parse_frame
from tests.test_calibration_acquisition import ScriptedLink
from tests.test_runtime_integration import BytePort
from tests.test_calibration_write import D5_SAMPLE

POINTS=[('DISCHG_I','A','11','+044.2500E-03',1820,'44.2500'),
 ('DISCHG_I','B','12','+000.3000E-03',61,'0.3000'),
 ('BATT_CHG','A','41','+001.8894E-03',2290,'1.8894'),
 ('BATT_CHG','B','42','+000.8050E-03',976,'0.8050'),
 ('BATT_V','A','21','+07.94000E+00',2649,'7.94000'),
 ('BATT_V','B','22','+04.95000E+00',1654,'4.95000')]
PHOTO={'41':'410008F244EC3B84','42':'420003D04449766E','21':'21000A5945F7E6EB','22':'22000676459B527F'}
SYSTEMS=('DISCHG_I','BATT_V','ACDC12V_V','BATT_CHG','12VOUT_V')
def f32(x):return struct.unpack('>f',struct.pack('>f',x))[0]
def value8(x):return struct.pack('>f',x).hex().upper()
def visible(data):return data.decode('ascii').replace('\r','<CR>').replace('\n','<LF>')
def frame_text(frame):return visible(frame).replace('\x02','[STX]').replace('\x03','[ETX]')
def run(mode):
 clock=FakeClock();link=ScriptedLink(clock,[])
 scenario=MockNF55GScenario([ScenarioStep.ack_response('D5',D5_SAMPLE)])
 nf=MockUART(clock=clock,scenario=scenario);ate=BytePort(max_write=1)
 app=FixtureApp(ate_uart=ate,nf55_uart=nf,clock=clock,external_link=link,calibration_sample_enabled=True)
 events=[];points=[]
 # 未観測の初期値はシミュレーションの仮定。現品から取得した値ではない。
 initial={'DISCHG_I':[(1820,44.0),(61,0.3)],'BATT_CHG':[(2289,1.85),(976,0.5)],
          'BATT_V':[(2648,8.0),(1652,5.0)],'ACDC12V_V':[(2786,11.0),(1013,4.0)],
          '12VOUT_V':[(2786,11.0),(1013,4.0)]}
 memory={k:[(adc,f32(v)) for adc,v in pairs] for k,pairs in initial.items()}
 def ask(command,expected=None):
  tx0=len(ate.tx);nf0=len(nf.tx_log);dmm0=len(link.requests)
  ate.rx.extend(command.encode('ascii')+b'\r')
  for _ in range(5000):
   app.service_once();clock.advance_ms(1)
   wire=bytes(ate.tx[tx0:])
   if wire.endswith(b'\r'):break
  else:raise AssertionError('No bounded ATE response: '+command)
  assert wire.count(b'\r')==1 and not wire.endswith(b'\n')
  text=wire[:-1].decode('ascii')
  if expected is not None:assert text==expected,(mode,command,text,expected)
  frames=[p for p in nf.tx_log[nf0:] if p.startswith(b'\x02')]
  row={'step':len(events)+1,'command':command,'reply':text,'wire_visible':visible(wire),'wire_hex':wire.hex().upper(),
       'dmm_requests':[r['command'].decode() for r in link.requests[dmm0:]],
       'nf_tx_frames':[frame_text(p) for p in frames],'nf_tx_hex':[p.hex().upper() for p in frames]}
  events.append(row)
  return text,row
 def ar_data():
  # 参考NF55G FWのAR: ADC6 + int32_t(point)のHEX8。Picoの処理とは分離する。
  return ''.join('{:06X}{:08X}'.format(adc,int(v)&0xffffffff)
                 for system in SYSTEMS for adc,v in memory[system]).encode()
 ask('TEST_START','OK');ask('INFO_REFRESH','OK')
 chosen=POINTS if mode=='reference_model' else [p for p in POINTS if p[2] in PHOTO]
 for target,point,tp,raw,adc,expected_text in chosen:
  answers=[b'F01\r\n',b'INIC1\r\n',b'TRS0\r\n',b'RN0,00000\r\n',b'00256\r\n',b'00000\r\n',b'00257\r\n',(raw+'\r\n').encode()]
  link.responses=[(0,a) for a in answers]
  measured,me=ask('CAL_MEASURE_'+target+' '+point+' 4000 MD?',expected_text)
  assert not link.responses
  assert me['dmm_requests']==['F?','INIC?','TRS?','RN?','MSR?','MSR?','MSR?','MD?']
  cached,qu=ask('CAL_MEASUREMENT_'+target+'? '+point,expected_text)
  assert not qu['dmm_requests'] and not qu['nf_tx_frames']
  token=app.measurements.latest_token(target,point);cache=dict(app.measurements.get(token))
  packed=f32(float(expected_text));idx=0 if point=='A' else 1
  memory[target][idx]=(adc,packed)
  (a,p1),(b,p2)=memory[target]
  denominator=a-b if a-b>0 else 1
  slope=f32(f32(f32(p1-p2)/denominator)*1000)
  calc=f32(slope*adc)
  response=(tp+'{:06X}'.format(adc)+value8(calc)).encode()
  basis='仮定初期値＋参考S1.15_r1式（各演算float32）'
  if mode=='photo_replay':
   response=PHOTO[tp].encode();calc=struct.unpack('>f',bytes.fromhex(PHOTO[tp][8:]))[0]
   basis='ユーザー提示AD応答の再生。実製品の今回の応答を予測するものではない'
  scenario.add(ScenarioStep.ack_response('AD',response))
  expected_reply='OK:CAL_WRITE:'+value8(packed)+':'+str(adc)+':'+response[8:].hex().upper()
  written,wr=ask('CAL_WRITE_'+target+' '+point,expected_reply)
  request=build_frame('AD',(tp+value8(packed)).encode())
  assert wr['nf_tx_hex']==[request.hex().upper()] and not wr['dmm_requests']
  scenario.add(ScenarioStep.ack_response('AR',ar_data()))
  readback,ar=ask('AR_READ_'+target+' '+point,str(int(packed)))
  invalid,iv=ask('CAL_MEASUREMENT_'+target+'? '+point,'ERR:CAL_MEASUREMENT_INVALID')
  assert not iv['dmm_requests'] and not iv['nf_tx_frames']
  points.append({'target':target,'point':point,'dmm_raw':raw,'measurement_reply':measured,'query_reply':cached,
                 'write_reply':written,'ar_reply':readback,'after_write_query':invalid,'adc_assumed':adc,
                 'input_value8':value8(packed),'calc_value':calc,'calc_hex':response[8:].decode(),
                 'calc_basis':basis,'ad_response_frame':frame_text(build_frame('AD',response)),
                 'ar_response_frame':frame_text(build_frame('AR',ar_data())),
                 'cache_signed_value_text':cache['value_text'],'cache_unit':cache['unit']})
 # 最終状態の全対象読戻し→終了→Cache失効を同じATE経路で確認。
 for target,point,tp,raw,adc,txt in chosen:
  scenario.add(ScenarioStep.ack_response('AR',ar_data()))
  ask('AR_READ_'+target+' '+point,str(int(memory[target][0 if point=='A' else 1][1])))
 ask('TEST_END','OK')
 for target,point,*_ in chosen:ask('CAL_MEASUREMENT_'+target+'? '+point,'ERR:CAL_MEASUREMENT_INVALID')
 assert scenario.handled_command_count==1+3*len(chosen)
 assert not app.logger.active and not app.logger.test_running
 assert all(parse_frame(p).cmd!='FU' for p in nf.tx_log if p.startswith(b'\x02'))
 return {'mode':mode,'scope':'Offline only. FakeClock / BytePort / ScriptedLink / MockUART; no machine or serial access.',
         'initial_memory_assumption':initial,'points':points,'ate_events':events,'nf_mock_command_count':scenario.handled_command_count,
         'all_response_endings':'CR only','calibration_limits_rev':__import__('calibration_limits').SETTINGS_REV}

RUNS={}
class SimulationChecks(unittest.TestCase):
 def test_six_points_complete_entire_program(self):
  self.assertEqual(len(RUNS['reference_model']['points']),6)
  self.assertEqual(RUNS['reference_model']['nf_mock_command_count'],19)
 def test_measurement_and_query_keep_all_decimal_places(self):
  for run in RUNS.values():
   for p in run['points']:self.assertEqual(p['measurement_reply'],p['query_reply'])
 def test_ad_input_is_unscaled_and_calc_is_encoded_as_ascii_hex(self):
  for run in RUNS.values():
   for p in run['points']:
    self.assertEqual(p['input_value8'],value8(float(p['measurement_reply'])))
    self.assertTrue(p['write_reply'].endswith(p['calc_hex'].encode().hex().upper()))
 def test_ar_model_loses_fraction_before_pico(self):
  self.assertEqual([p['ar_reply'] for p in RUNS['reference_model']['points']],['44','0','1','0','7','4'])
 def test_photo_replay_returns_exact_calc_bytes_without_numeric_decode(self):
  p=next(p for p in RUNS['photo_replay']['points'] if p['target']=='BATT_CHG' and p['point']=='B')
  self.assertEqual(p['write_reply'],'OK:CAL_WRITE:3F4E147B:976:3434343937363645')
  self.assertEqual(p['calc_value'],805.8504638671875)
  self.assertEqual(p['ar_reply'],'0')
 def test_query_is_silent_and_every_ate_reply_is_cr_terminated(self):
  for run in RUNS.values():
   for e in run['ate_events']:
    self.assertTrue(e['wire_hex'].endswith('0D'))
    if e['command'].startswith('CAL_MEASUREMENT_'):
     self.assertEqual(e['dmm_requests'],[]);self.assertEqual(e['nf_tx_frames'],[])

def main():
 for mode in ('reference_model','photo_replay'):
  RUNS[mode]=run(mode)
  (OUT/(mode+'.json')).write_text(json.dumps(RUNS[mode],ensure_ascii=False,indent=2),encoding='utf-8')
  with (OUT/(mode+'_ATE_Transcript.txt')).open('w',encoding='utf-8') as log:
   for e in RUNS[mode]['ate_events']:
    log.write(str(e['step'])+'. ATE -> Pico: '+e['command']+'<CR>\n')
    log.write('   Pico -> ATE: '+e['wire_visible']+'\n')
    log.write('   ATE RX HEX: '+e['wire_hex']+'\n')
    if e['dmm_requests']:log.write('   疑似DMM要求: '+', '.join(e['dmm_requests'])+'\n')
    for f in e['nf_tx_frames']:log.write('   Mock NF55G送信: '+f+'\n')
 with (OUT/'Simulation_Checks.log').open('w',encoding='utf-8') as log:
  checked=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(SimulationChecks))
 assert checked.wasSuccessful()
 sources=['src/main.py','src/calibration_acquisition.py','src/calibration_measurement.py','src/calibration_write.py','src/calibration_guard.py','src/nf55_decode.py','calibration_limits.py']
 (OUT/'Source_Hashes.json').write_text(json.dumps({p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in sources},indent=2),encoding='utf-8')
 print(json.dumps({'checks_passed':checked.testsRun,'points':RUNS['reference_model']['points'],'ate_commands':{k:len(v['ate_events']) for k,v in RUNS.items()}},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
