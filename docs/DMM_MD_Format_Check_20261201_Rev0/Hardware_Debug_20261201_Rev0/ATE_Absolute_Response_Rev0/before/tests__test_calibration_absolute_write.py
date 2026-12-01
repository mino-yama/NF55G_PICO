"""絶対値AD、厳密範囲保護、丸めを伴うAR値の無判定返却を検証する。"""
import struct
import unittest
from decimal import Decimal
from src.calibration_acquisition import acquisition_id
from src.calibration_measurement import MeasurementError
from src.calibration_write import absolute_write_value
from src.frame import build_frame
from src.mock_nf55g import ScenarioStep
from tests import test_direct_ad as direct_tests
from tests.test_calibration_write import AR_RESPONSE


class AbsoluteWriteTests(unittest.TestCase):
    def sample(self, *steps):
        h=direct_tests.DirectADTests();h.sample(*steps);return h

    def test_absolute_text_preserves_precision_and_exponent_sign(self):
        for source,expected in (('-1.8500','1.8500'),('-001.8500E-03','001.8500E-03'),
                                ('-0.0000','0.0000'),('+1.85','+1.85'),('1e-3','1e-3')):
            self.assertEqual(absolute_write_value(source),expected)
            self.assertEqual(Decimal(expected),abs(Decimal(source)))
        for source in ('NaN','-Inf','--1','-1 A','',None):
            with self.assertRaises(MeasurementError):absolute_write_value(source)

    def test_six_cache_points_write_magnitude_but_queries_keep_measured_sign(self):
        cases=(('DISCHG_I','A','11','-44.2500','mV'),('DISCHG_I','B','12','-0.3000','mV'),
               ('BATT_CHG','A','41','-1.8500','mV'),('BATT_CHG','B','42','-0.5000','mV'),
               ('BATT_V','A','21','-8.12500','V'),('BATT_V','B','22','-5.25000','V'))
        for target,point,type_point,value,unit in cases:
            with self.subTest(target=target,point=point):
                h=self.sample(ScenarioStep.ack_response('AD',type_point.encode()+b'00000144A8699A'))
                token=h.app.measurements.begin(target,point)
                h.app.measurements.complete(token,b'negative DMM raw',value,unit)
                self.assertEqual(h.ate(f'CAL_MEASUREMENT_{target}? {point}'),value)
                self.assertEqual(h.app.measurements.get(token)['value_text'],value)
                reply=h.ate(f'CAL_WRITE_{target} {point}')
                expected=struct.pack('>f',float(abs(Decimal(value)))).hex().upper()
                self.assertTrue(reply.startswith('OK:CAL_WRITE:'+expected+':'),reply)
                self.assertIn(build_frame('AD',(type_point+expected).encode()),h.uart.tx_log)
                self.assertNotIn(build_frame('AR'),h.uart.tx_log)
                self.assertIn('input='+value,str(h.app.logger.queue))
                self.assertIn('value='+value[1:],str(h.app.logger.queue))
                self.assertEqual(h.scenario.handled_command_count,2)

    def test_negative_direct_current_is_encoded_as_positive_float32(self):
        h=self.sample(ScenarioStep.ack_response('AD',b'4100000144A8699A'))
        value8=struct.pack('>f',1.85).hex().upper()
        self.assertTrue(h.ate('AD_4_A_-1.85').startswith('OK:AD_WRITE:4:A:'+value8+':'))
        self.assertIn(build_frame('AD',('41'+value8).encode()),h.uart.tx_log)
        self.assertNotIn(build_frame('AR'),h.uart.tx_log)

    def test_legacy_cache_id_path_also_writes_absolute_value(self):
        h=self.sample(ScenarioStep.ack_response('AD',b'4100000144A8699A'))
        token=h.app.measurements.begin('BATT_CHG','A')
        h.app.measurements.complete(token,b'raw','-1.85','mV')
        text=acquisition_id(token)
        self.assertEqual(h.ate('CAL_MEASUREMENT? '+text),'-1.85')
        self.assertEqual(h.ate('CAL_WRITE '+text),'OK:CAL_WRITE')
        self.assertIn(build_frame('AD',b'413FECCCCD'),h.uart.tx_log)

    def test_magnitude_outside_limit_is_not_rounded_into_permission_or_consumed(self):
        for value in ('-1.4799999999','-2.2200000001','-0.8072'):
            h=self.sample()
            token=h.app.measurements.begin('BATT_CHG','A')
            h.app.measurements.complete(token,b'raw',value,'mV')
            h.ate('CAL_MEASUREMENT_BATT_CHG? A')
            before=h.app.measurements.get(token)
            self.assertEqual(h.ate('CAL_WRITE_BATT_CHG A'),'ERR:CAL_WRITE_RANGE')
            self.assertEqual(h.app.measurements.get(token),before)
            self.assertEqual(h.app.calibration_write.queried[('BATT_CHG','A')],token)
            self.assertEqual(h.scenario.handled_command_count,1)
            self.assertEqual(h.ate('AD_4_A_'+value),'ERR:AD_WRITE_RANGE')
            self.assertEqual(h.scenario.handled_command_count,1)

    def test_rounded_or_different_ar_ref_is_returned_without_match_judgement(self):
        for ref in (b'00000000',b'00000001',b'00000002'):
            ar=AR_RESPONSE[:84]+b'000001'+ref+AR_RESPONSE[98:]
            h=self.sample(ScenarioStep.ack_response('AD',b'4100000144A8699A'),
                          ScenarioStep.ack_response('AR',ar))
            self.assertTrue(h.ate('AD_4_A_-1.85').startswith('OK:AD_WRITE:'))
            self.assertEqual(h.scenario.handled_command_count,2)
            self.assertEqual(h.ate('AR_READ_BATT_CHG A'),'OK:AR_READ:BATT_CHG:A:1:'+ref.decode())
            self.assertEqual(h.scenario.handled_command_count,3)
            self.assertIsNone(h.app.cache.get('AR'))
            self.assertEqual(h.ate('AD_VERIFY_BATT_CHG A'),'ERR:VERIFY_DISABLED')
            self.assertEqual(h.scenario.handled_command_count,3)


if __name__=='__main__':unittest.main()
