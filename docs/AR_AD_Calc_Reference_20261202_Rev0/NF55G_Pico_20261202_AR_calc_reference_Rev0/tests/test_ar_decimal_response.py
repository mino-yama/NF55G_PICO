"""ARの選択点REFだけをATE向け十進数とし、ADC/原文をログへ分離する。"""
import unittest
from src.calibration_write import ar_reference_reply
from src.mock_nf55g import ScenarioStep
from tests import test_direct_ad
from tests.test_calibration_write import AD_RESPONSE


class ARDecimalResponseTests(unittest.TestCase):
    def test_all_five_circuits_and_two_points_select_ref_not_adc(self):
        circuits = ('DISCHG_I', 'BATT_V', 'ACDC12V_V', 'BATT_CHG', '12VOUT_V')
        data = b''.join(('{:06X}{:08X}'.format(1000+i, 10+i)).encode() for i in range(10))
        for i, circuit in enumerate(circuits):
            for j, point in enumerate(('A', 'B')):
                with self.subTest(circuit=circuit, point=point):
                    h = test_direct_ad.DirectADTests()
                    h.sample(ScenarioStep.ack_response('AR', data))
                    reply = h.ate('AR_NF_READ_{} {}'.format(circuit, point))
                    self.assertEqual(reply, str(10+i*2+j))
                    self.assertRegex(reply, r'^\d+$')
                    self.assertEqual(h.scenario.handled_command_count, 2)
                    self.assertIsNone(h.app.cache.get('AR'))

    def test_exact_decimal_conversion_including_hex_letters_and_uint32_limit(self):
        for raw, expected in (('00000000', '0'), ('00000001', '1'),
                              ('0000000A', '10'), ('0000002A', '42'),
                              ('0000073A', '1850'), ('0000FFFF', '65535'),
                              ('00abcdef', '11259375'), ('FFFFFFFF', '4294967295')):
            self.assertEqual(ar_reference_reply(raw), expected)

    def test_invalid_ref_returns_error_instead_of_fake_numeric_zero(self):
        for raw in (b'00000G01', b' 0000001', b'0001.000', b'-0000001'):
            h = test_direct_ad.DirectADTests()
            h.sample(ScenarioStep.ack_response('AR', b'000001' + raw + b'00000100000001'*9))
            self.assertEqual(h.ate('AR_NF_READ_DISCHG_I A'), 'ERR:AR_NF_READ_RESPONSE')
        for raw in ('0000000', '000000001', None, '０'*8):
            with self.assertRaises(ValueError):
                ar_reference_reply(raw)

    def test_numeric_response_keeps_selected_adc_and_raw_ref_in_log(self):
        h = test_direct_ad.DirectADTests()
        h.sample(ScenarioStep.ack_response('AR', b'0003CD0000002A'*10))
        self.assertEqual(h.ate('AR_NF_READ_BATT_CHG B'), '42')
        rows = str(h.app.logger.queue)
        self.assertIn('ADC=973;REF_RAW=0000002A', rows)
        self.assertIn('AR_NF_READ', rows)

    def test_readback_does_not_restore_written_fraction_or_judge_match(self):
        h = test_direct_ad.DirectADTests()
        h.sample(ScenarioStep.ack_response('AD', AD_RESPONSE),
                 ScenarioStep.ack_response('AR', b'00000100000001'*10))
        self.assertEqual(h.ate('AD_4_A_1.85'), '1347.300048828125')
        self.assertEqual(h.ate('AR_NF_READ_BATT_CHG A'), '1')
        self.assertEqual(h.scenario.handled_command_count, 3)
