"""AR_READで直近AD calcを参考表示し、NF55G実読戻しと混同させない。"""
import unittest
from src.main import FixtureApp
from src.frame import build_frame
from src.mock_nf55g import FakeClock,MockUART,MockNF55GScenario,ScenarioStep
from tests.test_runtime_integration import BytePort

class ARCalcReferenceTests(unittest.TestCase):
 def fixture(self,*steps):
  clock=FakeClock();scenario=MockNF55GScenario(steps);nf=MockUART(clock=clock,scenario=scenario);ate=BytePort(max_write=1)
  app=FixtureApp(nf55_uart=nf,ate_uart=ate,clock=clock,calibration_sample_enabled=True)
  self.assertEqual(app.execute_ate_line('TEST_START'),'OK')
  app.cache.validate('INFO',{'FW_REV':'S1.14B','UNIT_SERIAL':'000001'},'D5')
  return app,ate,nf,scenario
 def ask(self,app,ate,cmd):
  start=len(ate.tx);ate.rx.extend(cmd.encode()+b'\r')
  for _ in range(1000):
   app.service_once();app.clock.advance_ms(1)
   wire=bytes(ate.tx[start:])
   if wire.endswith(b'\r'):return wire
  self.fail('No ATE result')
 def test_no_ad_returns_unavailable_without_sending_ar(self):
  app,ate,nf,s=self.fixture()
  self.assertEqual(self.ask(app,ate,'AR_READ_BATT_CHG B'),b'ERR:AR_CALC_UNAVAILABLE\r')
  self.assertEqual(nf.tx_log,[])
 def test_direct_ad_then_repeated_ar_reference_returns_exact_calc_and_no_ar(self):
  app,ate,nf,s=self.fixture(ScenarioStep.ack_response('AD',b'420003D1444983FB'))
  self.assertEqual(self.ask(app,ate,'AD_4_B_0.8094'),b'806.06219482421875\r')
  before=list(nf.tx_log)
  for _ in range(3):self.assertEqual(self.ask(app,ate,'AR_READ_BATT_CHG B'),b'806.06219482421875\r')
  self.assertEqual(nf.tx_log,before);self.assertEqual(s.handled_command_count,1)
  self.assertIsNone(app.cache.get('AR'))
 def test_cache_write_and_legacy_id_are_reference_sources(self):
  from src.calibration_acquisition import acquisition_id
  for legacy in (False,True):
   app,ate,nf,s=self.fixture(ScenarioStep.ack_response('AD',b'410008F444EC2BFD'))
   token=app.measurements.begin('BATT_CHG','A');app.measurements.complete(token,b'DMM','-1.8934','mV')
   self.assertEqual(app.execute_ate_line('CAL_MEASUREMENT_BATT_CHG? A'),'1.8934')
   cmd='CAL_WRITE '+acquisition_id(token) if legacy else 'CAL_WRITE_BATT_CHG A'
   self.assertEqual(app.execute_ate_line(cmd),'1889.3746337890625')
   self.assertEqual(app.execute_ate_line('AR_READ_BATT_CHG A'),'1889.3746337890625')
   self.assertNotIn(build_frame('AR'),nf.tx_log)
 def test_all_five_circuits_and_two_points_are_separate(self):
  types={'DISCHG_I':'1','BATT_V':'2','ACDC12V_V':'3','BATT_CHG':'4','12VOUT_V':'5'}
  values={'DISCHG_I':('44.25','0.3'),'BATT_V':('7.94','4.95'),'BATT_CHG':('1.8934','0.8094')}
  for target,t in types.items():
   for i,point in enumerate(('A','B')):
    app,ate,nf,s=self.fixture(ScenarioStep.ack_response('AD',(t+str(i+1)+'00000145F89CEC').encode()))
    v=values.get(target,('11','4'))[i]
    self.assertEqual(app.execute_ate_line('AD_'+t+'_'+point+'_'+v),'7955.615234375')
    self.assertEqual(app.execute_ate_line('AR_READ_'+target+' '+point),'7955.615234375')
    self.assertEqual(app.execute_ate_line('AR_READ_'+target+' '+('B' if point=='A' else 'A')),'ERR:AR_CALC_UNAVAILABLE')
 def test_latest_success_replaces_same_point(self):
  app,ate,nf,s=self.fixture(ScenarioStep.ack_response('AD',b'420003D14448E230'),ScenarioStep.ack_response('AD',b'420003D1444983FB'))
  app.execute_ate_line('AD_4_B_0.8170');self.assertEqual(app.execute_ate_line('AR_READ_BATT_CHG B'),'803.5341796875')
  app.execute_ate_line('AD_4_B_0.8094');self.assertEqual(app.execute_ate_line('AR_READ_BATT_CHG B'),'806.06219482421875')
 def test_failures_invalidate_old_reference(self):
  cases=[('AD_4_B_0.1',None,'ERR:AD_WRITE_RANGE'),
   ('AD_4_B_0.8170',ScenarioStep.resp_timeout(),'ERR:AD_WRITE_RESP_TIMEOUT:AMBIGUOUS=1'),
   ('AD_4_B_0.8170',ScenarioStep.ack_response('AD',b'420003D17FC00001'),'ERR:AD_WRITE_RESPONSE:AMBIGUOUS=1'),
   ('CAL_WRITE_BATT_CHG B',None,'ERR:CAL_MEASUREMENT_INVALID')]
  for cmd,step,err in cases:
   steps=[ScenarioStep.ack_response('AD',b'420003D1444983FB')]+([step] if step else [])
   app,ate,nf,s=self.fixture(*steps)
   app.execute_ate_line('AD_4_B_0.8094')
   self.assertEqual(app.execute_ate_line(cmd),err)
   self.assertEqual(app.execute_ate_line('AR_READ_BATT_CHG B'),'ERR:AR_CALC_UNAVAILABLE')
 def test_end_and_new_trial_clear_reference(self):
  app,ate,nf,s=self.fixture(ScenarioStep.ack_response('AD',b'420003D1444983FB'))
  app.execute_ate_line('AD_4_B_0.8094');self.assertEqual(app.execute_ate_line('TEST_END'),'OK')
  self.assertEqual(app.execute_ate_line('AR_READ_BATT_CHG B'),'ERR:CAL_NO_ACTIVE_TRIAL')
  self.assertEqual(app.execute_ate_line('TEST_START'),'OK')
  app.cache.validate('INFO',{'FW_REV':'S1.14B','UNIT_SERIAL':'000001'},'D5')
  self.assertEqual(app.execute_ate_line('AR_READ_BATT_CHG B'),'ERR:AR_CALC_UNAVAILABLE')
 def test_product_identity_change_cannot_reuse_reference(self):
  app,ate,nf,s=self.fixture(ScenarioStep.ack_response('AD',b'420003D1444983FB'))
  app.execute_ate_line('AD_4_B_0.8094')
  app.cache.validate('INFO',{'FW_REV':'S1.14B','UNIT_SERIAL':'000832'},'D5')
  self.assertEqual(app.execute_ate_line('AR_READ_BATT_CHG B'),'ERR:AR_CALC_UNAVAILABLE')
 def test_real_nf55_ar_is_explicit_and_does_not_overwrite_reference(self):
  app,ate,nf,s=self.fixture(ScenarioStep.ack_response('AD',b'420003D1444983FB'),ScenarioStep.ack_response('AR',b'0003D100000000'*10))
  app.execute_ate_line('AD_4_B_0.8094')
  self.assertEqual(app.execute_ate_line('AR_NF_READ_BATT_CHG B'),'0')
  self.assertEqual(app.execute_ate_line('AR_READ_BATT_CHG B'),'806.06219482421875')
  self.assertEqual(nf.tx_log.count(build_frame('AR')),1)
 def test_logs_identify_historical_ad_source_not_nf55_ar(self):
  app,ate,nf,s=self.fixture(ScenarioStep.ack_response('AD',b'420003D1444983FB'))
  app.execute_ate_line('AD_4_B_0.8094');app.execute_ate_line('AR_READ_BATT_CHG B')
  logs=str(app.logger.queue)
  for text in ('CALC_REFERENCE','source=LAST_AD_RESPONSE','NF55G_TX=0','CALC_RAW=444983FB','AD_ADC=977'):
   self.assertIn(text,logs)
 def test_signed_zero_is_a_valid_reference(self):
  app,ate,nf,s=self.fixture(ScenarioStep.ack_response('AD',b'420003D180000000'))
  self.assertEqual(app.execute_ate_line('AD_4_B_0.8094'),'-0.0')
  self.assertEqual(self.ask(app,ate,'AR_READ_BATT_CHG B'),b'-0.0\r')
if __name__=='__main__':unittest.main()
