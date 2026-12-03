"""ユーザー提示フレームの独立解析と現行ATE経路のオフライン再現。機器接続なし。"""
import hashlib,json,struct,sys,unittest
from pathlib import Path
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
sys.path.insert(0,str(ROOT))
from src.frame import parse_frame,build_frame
from src.nf55_decode import decode_ar
from src.calibration_write import encode_ad_value,ar_reference_reply
from src.main import FixtureApp
from src.mock_nf55g import FakeClock,MockUART,MockNF55GScenario,ScenarioStep
from tests.test_runtime_integration import BytePort

AR_DATA=('00071C0000001E' '00003D00000001' '000A5800000007' '00067400000004'
         '000AE20000000B' '0003F500000004' '0008F100000001' '0003D000000000'
         '000AE20000000B' '0003F500000004').encode()
AR_FRAME=b'\x02AR'+AR_DATA+b'\x0314'
ROWS=[('BATT_CHG','A','1.8894','410008F244EC3B84','04','mA'),
      ('BATT_CHG','B','0.805','420003D04449766E','08','mA'),
      ('BATT_V','A','7.94','21000A5945F7E6EB','7C','mV'),
      ('BATT_V','B','4.95','22000676459B527F','0D','mV')]
def float32(raw):return struct.unpack('>f',bytes.fromhex(raw))[0]
def ate_reply(target,point,data=AR_DATA):
 clock=FakeClock();scenario=MockNF55GScenario([ScenarioStep.ack_response('AR',data)])
 nf=MockUART(clock=clock,scenario=scenario)
 ate=BytePort(('AR_READ_'+target+' '+point+'\r').encode(),max_write=1)
 app=FixtureApp(ate_uart=ate,nf55_uart=nf,clock=clock,calibration_sample_enabled=True)
 assert app.execute_ate_line('TEST_START')=='OK'
 app.cache.validate('INFO',{'FW_REV':'S1.14B','UNIT_SERIAL':'000001'},'D5')
 for _ in range(100):app.service_once()
 assert scenario.handled_command_count==1
 assert nf.tx_log.count(build_frame('AR'))==1
 return bytes(ate.tx)
class InvestigationTests(unittest.TestCase):
 def test_four_ad_frames_bcc_adc_and_exact_float(self):
  expected=[1889.85986328125,805.8504638671875,7932.86474609375,4970.31201171875]
  adcs=[2290,976,2649,1654]
  for row,want,adc in zip(ROWS,expected,adcs):
   _,_,_,data,bcc,_=row
   f=parse_frame(b'\x02AD'+data.encode()+b'\x03'+bcc.encode(),expected_cmd='AD',expected_length=16)
   self.assertEqual(int(f.data[2:8],16),adc)
   self.assertEqual(float32(f.data[8:].decode()),want)
 def test_ad_0_805_request_has_no_1000_scale(self):
  f=parse_frame(b'\x02AD423F4E147B\x0374',expected_cmd='AD',expected_length=10)
  self.assertEqual(encode_ad_value('0.805').hex().upper(),f.data[2:].decode())
  self.assertAlmostEqual(float32(f.data[2:].decode()),0.805,places=7)
 def test_ar_image_transcript_length_bcc_and_chg_fields(self):
  f=parse_frame(AR_FRAME,expected_cmd='AR',expected_length=140)
  d=decode_ar(f.data)
  self.assertEqual(d['AR_BATT_CHG_A_ADC'],2289)
  self.assertEqual(d['AR_BATT_CHG_A_REF_RAW'],'00000001')
  self.assertEqual(d['AR_BATT_CHG_B_ADC'],976)
  self.assertEqual(d['AR_BATT_CHG_B_REF_RAW'],'00000000')
 def test_all_ten_selected_ar_fields_reach_ate_without_float_rounding(self):
  expected=['30','1','7','4','11','4','1','0','11','4']
  k=0
  for target in ('DISCHG_I','BATT_V','ACDC12V_V','BATT_CHG','12VOUT_V'):
   for point in ('A','B'):
    self.assertEqual(ate_reply(target,point),(expected[k]+'\r').encode());k+=1
 def test_screen_tiny_numbers_match_integer_bits_reinterpreted_as_float(self):
  for ref,expected in [('0000001E',4.203895392974451e-44),('00000001',1.401298464324817e-45),('00000004',5.605193857299268e-45),('00000007',9.80908925027372e-45),('0000000B',1.5414283107572988e-44)]:
   self.assertEqual(float32(ref),expected)
 def test_relabeling_ar_float_without_protocol_change_would_be_wrong(self):
  self.assertEqual(ar_reference_reply('00000000'),'0')
  self.assertEqual(ar_reference_reply('00000001'),'1')
  self.assertEqual(ar_reference_reply('4449766E'),str(int('4449766E',16)))
  self.assertNotEqual(ar_reference_reply('4449766E'),str(float32('4449766E')))

def main():
 ad=[]
 for target,point,input_text,data,bcc,unit in ROWS:
  f=parse_frame(b'\x02AD'+data.encode()+b'\x03'+bcc.encode(),expected_cmd='AD',expected_length=16)
  adc=int(f.data[2:8],16);calc_hex=f.data[8:].decode();calc=float32(calc_hex)
  ad.append(dict(target=target,point=point,input_decimal=input_text,adc=adc,calc_hex=calc_hex,
                 calc_float32=calc,unit_as_user_supplied=unit,bcc=bcc,bcc_verified=True,
                 ratio_calc_to_adc=calc/adc,ascii_field_hex=f.data[8:].hex().upper()))
 ar=[];decoded=decode_ar(parse_frame(AR_FRAME,expected_cmd='AR',expected_length=140).data)
 for target in ('DISCHG_I','BATT_V','ACDC12V_V','BATT_CHG','12VOUT_V'):
  for point in ('A','B'):
   key='AR_'+target+'_'+point;raw=decoded[key+'_REF_RAW']
   ar.append(dict(target=target,point=point,adc=decoded[key+'_ADC'],ref_hex=raw,integer=int(raw,16),
                  wrong_float_interpretation=float32(raw),current_ate=ate_reply(target,point).decode()))
 images={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (OUT/'images').glob('*.JPEG')}
 result={'scope':'Offline only; no device/serial access; no FW changes','ad_request_hex':'3F4E147B',
         'ad_request_float32':float32('3F4E147B'),'ar_image_manual_transcription':AR_FRAME.hex().upper(),
         'ar_data_ascii':AR_DATA.decode(),'ar_data_length':len(AR_DATA),'ar_bcc':'14','ad':ad,'ar':ar,'images_sha256':images}
 (OUT/'Analysis_Rev0.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
 with (OUT/'Offline_Tests_Rev0.log').open('w',encoding='utf-8') as log:
  tested=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(InvestigationTests))
 print(json.dumps({'ad':ad,'ar':ar,'tests_run':tested.testsRun,'tests_passed':tested.wasSuccessful()},indent=2))
 if not tested.wasSuccessful():raise SystemExit(1)
if __name__=='__main__':main()
