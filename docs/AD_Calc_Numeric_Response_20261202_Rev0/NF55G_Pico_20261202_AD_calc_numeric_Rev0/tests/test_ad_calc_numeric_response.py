"""NF55G AD calcの精度・UART・異常応答・各ATE入口を検証する。実機接続なし。"""
import random
import struct
import unittest
from decimal import Decimal
from src.calibration_acquisition import acquisition_id
from src.calibration_write import ad_calculated_reply
from src.frame import build_frame
from src.main import FixtureApp
from src.mock_nf55g import FakeClock,MockUART,MockNF55GScenario,ScenarioStep
from tests.test_runtime_integration import BytePort

CSV_CASES=(('BATT_CHG','B','42','0.8170','0003D1','4448E230','803.5341796875'),
 ('BATT_CHG','A','41','1.9013','0008F3','44EC505A','1890.510986328125'),
 ('BATT_V','A','21','7.93973','000A57','45F83C38','7943.52734375'),
 ('BATT_V','B','22','4.95354','000673','459AB000','4950.0'),
 ('DISCHG_I','A','11','43.8016','000A42','472AE41E','43748.1171875'))

class ADCalcNumericTests(unittest.TestCase):
 def fixture(self,data):
  clock=FakeClock();scenario=MockNF55GScenario([ScenarioStep.ack_response('AD',data)])
  nf=MockUART(clock=clock,scenario=scenario)
  ate=BytePort(max_write=1)
  app=FixtureApp(ate_uart=ate,nf55_uart=nf,clock=clock,calibration_sample_enabled=True)
  self.assertEqual(app.execute_ate_line('TEST_START'),'OK')
  app.cache.validate('INFO',{'FW_REV':'S1.14B','UNIT_SERIAL':'000001'},'D5')
  return app,ate,nf,scenario
 def ask(self,app,ate,command):
  start=len(ate.tx);ate.rx.extend(command.encode()+b'\r')
  for _ in range(1000):
   app.service_once();app.clock.advance_ms(1)
   wire=bytes(ate.tx[start:])
   if wire.endswith(b'\r'):return wire
  self.fail('No ATE response')
 def candidate(self,app,target,point,text):
  token=app.measurements.begin(target,point)
  app.measurements.complete(token,b'DMM',text,'V' if target=='BATT_V' else 'mV')
  app.calibration_write.mark_queried(token)
  return token
 def test_five_real_csv_responses_keep_exact_value(self):
  for target,point,tp,value,adc,raw,expected in CSV_CASES:
   with self.subTest(target=target,point=point):
    self.assertEqual(ad_calculated_reply(raw.encode()),expected)
    number=struct.unpack('>f',bytes.fromhex(raw))[0]
    self.assertEqual(Decimal(expected),Decimal.from_float(number))
 def test_photo_calc_responses_keep_exact_value(self):
  for raw,expected in [('44EC3B84','1889.85986328125'),('4449766E','805.8504638671875'),
                       ('45F7E6EB','7932.86474609375'),('459B527F','4970.31201171875')]:
   self.assertEqual(ad_calculated_reply(raw.encode()),expected)
 def test_finite_extremes_and_deterministic_binary32_samples(self):
  rng=random.Random(20261202)
  bits=[0,0x80000000,1,0x80000001,0x007fffff,0x00800000,0x7f7fffff,0xff7fffff]
  bits += [rng.getrandbits(32) for _ in range(2048)]
  for word in bits:
   if (word>>23)&255==255:continue
   raw=('{:08X}'.format(word)).encode()
   text=ad_calculated_reply(raw)
   self.assertRegex(text,r'^-?[0-9]+[.][0-9]+$')
   self.assertLessEqual(len(text),152)
   number=struct.unpack('>f',word.to_bytes(4,'big'))[0]
   self.assertEqual(Decimal(text),Decimal.from_float(number))
   self.assertEqual(struct.pack('>f',float(text)),word.to_bytes(4,'big'))
 def test_signed_zero_and_negative_value_are_not_absolute_or_scaled(self):
  for raw,text in [(b'00000000','0.0'),(b'80000000','-0.0'),(b'C448E230','-803.5341796875')]:
   self.assertEqual(ad_calculated_reply(raw),text)
 def test_malformed_nan_and_inf_are_rejected(self):
  for raw in [None,'4448E230',b'',b'4448E23',b'4448E2300',b'4(*444-+',b'0000000G',
              b'7F800000',b'FF800000',b'7FC00000',b'FFC00001',b'7F800001',bytes([255])+b'0000000']:
   with self.subTest(raw=raw),self.assertRaises(ValueError):ad_calculated_reply(raw)
 def test_csv_responses_through_cache_write_and_one_byte_ate_uart(self):
  for target,point,tp,value,adc,raw,expected in CSV_CASES:
   with self.subTest(target=target,point=point):
    app,ate,nf,scenario=self.fixture((tp+adc+raw).encode())
    self.candidate(app,target,point,value)
    self.assertEqual(self.ask(app,ate,'CAL_WRITE_'+target+' '+point),(expected+'\r').encode())
    self.assertIn(build_frame('AD',tp.encode()+struct.pack('>f',float(value)).hex().upper().encode()),nf.tx_log)
    self.assertEqual(scenario.handled_command_count,1)
    self.assertNotIn(build_frame('AR'),nf.tx_log)
    self.assertEqual(app.execute_ate_line('CAL_MEASUREMENT_'+target+'? '+point),'ERR:CAL_MEASUREMENT_INVALID')
 def test_legacy_id_and_direct_ad_return_same_received_calc(self):
  for mode in ('legacy','direct'):
   app,ate,nf,scenario=self.fixture(b'410008F34448E230')
   token=self.candidate(app,'BATT_CHG','A','-1.85')
   command='CAL_WRITE '+acquisition_id(token) if mode=='legacy' else 'AD_4_A_-1.85'
   self.assertEqual(self.ask(app,ate,command),b'803.5341796875\r')
   self.assertIn(build_frame('AD',b'413FECCCCD'),nf.tx_log)
 def test_invalid_calc_is_ambiguous_invalidates_and_keeps_raw_log(self):
  for direct in (False,True):
   for raw in ('4(*444-+','7FC00001','7F800000','FF800000'):
    with self.subTest(direct=direct,raw=raw):
     data=('420003D1'+raw).encode()
     app,ate,nf,scenario=self.fixture(data)
     self.candidate(app,'BATT_CHG','B','0.8170')
     for name in ('DATA','AR','STATUS'):app.cache.validate(name,{'sentinel':1},'test')
     command='AD_4_B_0.8170' if direct else 'CAL_WRITE_BATT_CHG B'
     prefix='AD_WRITE' if direct else 'CAL_WRITE'
     reply=app.execute_ate_line(command)
     self.assertEqual(reply,'ERR:'+prefix+'_RESPONSE:AMBIGUOUS=1')
     self.assertIsNone(app.cache.get('DATA'));self.assertIsNone(app.cache.get('AR'))
     self.assertIsNotNone(app.cache.get('STATUS'));self.assertIsNotNone(app.cache.get('INFO'))
     self.assertEqual(scenario.handled_command_count,1)
     logs=str(app.logger.queue)
     self.assertIn('ambiguous=1',logs)
     self.assertIn(build_frame('AD',data).hex(),logs.lower())
     self.assertEqual(app.execute_ate_line('CAL_MEASUREMENT_BATT_CHG? B'),'ERR:CAL_MEASUREMENT_INVALID')
 def test_valid_calc_keeps_adc_hex_and_input_in_log(self):
  app,ate,nf,scenario=self.fixture(b'420003D14448E230')
  self.candidate(app,'BATT_CHG','B','0.8170')
  self.assertEqual(app.execute_ate_line('CAL_WRITE_BATT_CHG B'),'803.5341796875')
  logs=str(app.logger.queue)
  for text in ('AD_ADC=977','CALC_RAW=4448E230','CALC_ASCII_HEX=3434343845323330',
               'VALUE8=3F5126E9','AD_DATA=423F5126E9','803.5341796875'):
   self.assertIn(text,logs)
 def test_invalid_response_target_and_adc_do_not_return_numeric_value(self):
  for data in (b'410003D14448E230',b'420003G14448E230'):
   app,ate,nf,scenario=self.fixture(data)
   self.candidate(app,'BATT_CHG','B','0.8170')
   self.assertEqual(app.execute_ate_line('CAL_WRITE_BATT_CHG B'),'ERR:CAL_WRITE_RESPONSE:AMBIGUOUS=1')
 def test_zero_calc_is_a_numeric_success_even_with_nonzero_input(self):
  app,ate,nf,scenario=self.fixture(b'420003D100000000')
  self.candidate(app,'BATT_CHG','B','0.8170')
  self.assertEqual(self.ask(app,ate,'CAL_WRITE_BATT_CHG B'),b'0.0\r')
if __name__=='__main__':unittest.main()
