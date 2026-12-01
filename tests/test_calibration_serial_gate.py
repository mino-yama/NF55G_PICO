"""暫定号機照合OFFでも、FW条件・範囲保護・明示読戻しを維持する。"""
import unittest
from unittest.mock import patch
from src import config
from src.mock_nf55g import ScenarioStep
from tests import test_direct_ad
from tests.test_calibration_write import AD_RESPONSE, AR_RESPONSE


class CalibrationSerialGateTests(unittest.TestCase):
    def fixture(self, *steps, fw='S1.14B', serial='000832'):
        helper = test_direct_ad.DirectADTests()
        helper.sample(*steps)
        helper.app.cache.validate('INFO', {'FW_REV': fw, 'UNIT_SERIAL': serial}, 'D5')
        return helper

    def test_false_permits_other_serial_direct_write_and_raw_read(self):
        with patch.object(config, 'CALIBRATION_SAMPLE_SERIAL_CHECK_ENABLED', False):
            h = self.fixture(ScenarioStep.ack_response('AD', AD_RESPONSE),
                             ScenarioStep.ack_response('AR', AR_RESPONSE))
            self.assertTrue(h.ate('AD_4_A_-1.85').startswith('OK:AD_WRITE:4:A:3FECCCCD:'))
            self.assertEqual(h.ate('AR_READ_BATT_CHG A'), '1')
            self.assertEqual(h.scenario.handled_command_count, 3)

    def test_false_permits_queried_cache_write_for_other_serial(self):
        with patch.object(config, 'CALIBRATION_SAMPLE_SERIAL_CHECK_ENABLED', False):
            h = self.fixture(ScenarioStep.ack_response('AD', AD_RESPONSE))
            token = h.app.measurements.begin('BATT_CHG', 'A')
            h.app.measurements.complete(token, b'raw', '-1.85', 'mV')
            self.assertEqual(h.ate('CAL_MEASUREMENT_BATT_CHG? A'), '1.85')
            self.assertTrue(h.ate('CAL_WRITE_BATT_CHG A').startswith('OK:CAL_WRITE:3FECCCCD:'))

    def test_true_rejects_other_serial_on_write_and_read(self):
        with patch.object(config, 'CALIBRATION_SAMPLE_SERIAL_CHECK_ENABLED', True):
            h = self.fixture()
            for command in ('AD_4_A_1.85', 'CAL_WRITE_BATT_CHG A', 'AR_READ_BATT_CHG A'):
                self.assertEqual(h.ate(command), 'ERR:CAL_SAMPLE_IDENTITY')
            self.assertEqual(h.scenario.handled_command_count, 1)

    def test_true_still_permits_original_serial(self):
        with patch.object(config, 'CALIBRATION_SAMPLE_SERIAL_CHECK_ENABLED', True):
            h = self.fixture(ScenarioStep.ack_response('AR', AR_RESPONSE), serial='000001')
            self.assertEqual(h.ate('AR_READ_BATT_CHG A'), '1')

    def test_false_does_not_bypass_firmware_info_or_serial_validity(self):
        with patch.object(config, 'CALIBRATION_SAMPLE_SERIAL_CHECK_ENABLED', False):
            for fw, serial in (('S1.14A', '000832'), ('S1.14B', None),
                               ('S1.14B', '832'), ('S1.14B', 'ABC832')):
                h = self.fixture(fw=fw, serial=serial)
                self.assertEqual(h.ate('AD_4_A_1.85'), 'ERR:CAL_SAMPLE_IDENTITY')
                self.assertEqual(h.ate('AR_READ_BATT_CHG A'), 'ERR:CAL_SAMPLE_IDENTITY')
                self.assertEqual(h.scenario.handled_command_count, 1)
            h.app.cache.invalidate_many(('INFO',))
            self.assertEqual(h.ate('AR_READ_BATT_CHG A'), 'ERR:CAL_SAMPLE_IDENTITY')

    def test_false_preserves_a_point_range_rejection(self):
        with patch.object(config, 'CALIBRATION_SAMPLE_SERIAL_CHECK_ENABLED', False):
            h = self.fixture()
            self.assertEqual(h.ate('AD_4_A_-0.8070'), 'ERR:AD_WRITE_RANGE')
            self.assertEqual(h.scenario.handled_command_count, 1)

    def test_missing_setting_defaults_to_serial_check(self):
        with patch.object(config, 'CALIBRATION_SAMPLE_SERIAL_CHECK_ENABLED', True):
            del config.CALIBRATION_SAMPLE_SERIAL_CHECK_ENABLED
            h = self.fixture()
            self.assertEqual(h.ate('AR_READ_BATT_CHG A'), 'ERR:CAL_SAMPLE_IDENTITY')
