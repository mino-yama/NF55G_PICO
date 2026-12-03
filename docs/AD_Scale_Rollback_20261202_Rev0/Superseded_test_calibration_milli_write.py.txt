"""ADだけをmA/mV化し、ATE照会の倍率とA/Vの範囲規格を保持する。"""
import struct
import unittest
from unittest.mock import patch

from src import calibration_guard as guard
from src.calibration_measurement import MeasurementError
from src.calibration_write import encode_ad_value
from src.frame import build_frame
from src.mock_nf55g import ScenarioStep
from tests import test_direct_ad as direct_tests


class MilliWriteTests(unittest.TestCase):
    def test_charge_b_keeps_ate_decimal_and_sends_807_5_ma(self):
        h = direct_tests.DirectADTests()
        h.sample(ScenarioStep.ack_response('AD', b'4200000144A8699A'))
        token = h.app.measurements.begin('BATT_CHG', 'B')
        h.app.measurements.complete(token, b'original DMM', '-0.8075', 'mV')
        self.assertEqual(h.ate('CAL_MEASUREMENT_BATT_CHG? B'), '0.8075')
        self.assertTrue(h.ate('CAL_WRITE_BATT_CHG B').startswith('OK:CAL_WRITE:4449E000:'))
        self.assertIn(build_frame('AD', b'424449E000'), h.uart.tx_log)
        self.assertIn('wire_scale=1000;wire_unit=mA', str(h.app.logger.queue))
        self.assertEqual(h.scenario.handled_command_count, 2)

    def test_voltage_direct_sends_mv_without_integer_truncation(self):
        h = direct_tests.DirectADTests()
        h.sample(ScenarioStep.ack_response('AD', b'2100000144A8699A'))
        value8 = struct.pack('>f', 8125.25).hex().upper()
        self.assertTrue(h.ate('AD_2_A_8.12525').startswith('OK:AD_WRITE:2:A:' + value8 + ':'))
        self.assertIn(build_frame('AD', ('21' + value8).encode()), h.uart.tx_log)
        self.assertIn('wire_scale=1000;wire_unit=mV', str(h.app.logger.queue))

    def test_wire_conversion_checks_float32_after_scaling(self):
        for value in ('3.5e35', '1e-99', 'NaN', 'Inf'):
            with self.subTest(value=value), self.assertRaises(MeasurementError):
                encode_ad_value(value, scale=1000)
        self.assertEqual(encode_ad_value('1.85e0', scale=1000), bytes.fromhex('44E74000'))
        self.assertEqual(encode_ad_value('0', scale=1000), b'\x00' * 4)

    def test_scaled_overflow_is_rejected_before_nf55g_access(self):
        h = direct_tests.DirectADTests()
        h.sample()
        self.assertEqual(h.ate('AD_3_A_3.5e35'), 'ERR:AD_VALUE')
        self.assertEqual(h.scenario.handled_command_count, 1)

    def test_settings_must_remain_representable_in_wire_units(self):
        with patch.object(guard.settings, 'BATT_V_A_UPPER', 3.5e35):
            h = direct_tests.DirectADTests()
            h.sample()
            self.assertEqual(h.ate('AD_4_A_1.85'), 'ERR:AD_WRITE_SETTINGS')
            self.assertEqual(h.scenario.handled_command_count, 1)


if __name__ == '__main__':
    unittest.main()
