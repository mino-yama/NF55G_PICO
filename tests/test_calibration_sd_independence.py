"""SD保存障害と校正実行条件を分離し、試行境界・既存保護を維持する。"""
import unittest

from src.frame import build_frame
from src.main import FixtureApp
from src.mock_nf55g import MockNF55GScenario, MockUART, ScenarioStep
from tests.test_calibration_write import D5_SAMPLE, AD_RESPONSE, AR_RESPONSE


class CalibrationSDIndependenceTests(unittest.TestCase):
    def fixture(self, status='OK', steps=()):
        scenario = MockNF55GScenario([
            ScenarioStep.ack_response('D5', D5_SAMPLE), *steps])
        uart = MockUART(scenario=scenario)
        app = FixtureApp(nf55_uart=uart, calibration_sample_enabled=True)
        app.logger.sd_sink.status = status
        return app, uart, scenario

    def assert_calibration(self, app, uart, scenario):
        ate = app.execute_ate_line
        self.assertEqual(ate('AD_4_A_1.85'), '1347.300048828125')
        self.assertIn(build_frame('AD', b'413FECCCCD'), uart.tx_log)
        count = scenario.handled_command_count
        self.assertEqual(ate('AD_READ_BATT_CHG A'), '1347.300048828125')
        self.assertEqual(scenario.handled_command_count, count)
        self.assertEqual(ate('AR_READ_BATT_CHG A'), '1.0')
        self.assertEqual(ate('AR_NF_READ_BATT_CHG A'), '1')
        self.assertEqual(scenario.handled_command_count, count + 2)

    @staticmethod
    def steps():
        return (ScenarioStep.ack_response('AD', AD_RESPONSE),
                ScenarioStep.ack_response('AR', AR_RESPONSE),
                ScenarioStep.ack_response('AR', AR_RESPONSE))

    def test_sd_start_failures_do_not_block_calibration(self):
        for status in ('OK', 'NO_CARD', 'MOUNT_ERR', 'WRITE_ERR', 'OPEN_ERR', 'FULL'):
            with self.subTest(status=status):
                app, uart, scenario = self.fixture(status, self.steps())
                ate = app.execute_ate_line
                self.assertEqual(ate('TEST_START'), 'OK')
                self.assertTrue(app.logger.test_running)
                self.assertEqual(app.logger.active, status == 'OK')
                self.assertEqual(ate('INFO_REFRESH'), 'OK')
                self.assert_calibration(app, uart, scenario)
                if status != 'OK':
                    self.assertEqual(ate('SD_STATUS?'), status)
                    self.assertGreater(int(ate('LOG_DROP_COUNT?')), 0)
                self.assertEqual(ate('TEST_END'), 'OK')
                count = scenario.handled_command_count
                for command in ('AD_4_A_1.85', 'AD_READ_BATT_CHG A',
                                'AR_READ_BATT_CHG A', 'AR_NF_READ_BATT_CHG A'):
                    self.assertEqual(ate(command), 'ERR:CAL_NO_ACTIVE_TRIAL')
                self.assertEqual(scenario.handled_command_count, count)

    def test_write_failure_mid_trial_preserves_calibration(self):
        app, uart, scenario = self.fixture(steps=self.steps())
        ate = app.execute_ate_line
        self.assertEqual(ate('TEST_START'), 'OK')
        self.assertEqual(ate('INFO_REFRESH'), 'OK')
        app.logger.sd_sink.status = 'WRITE_ERR'
        app.logger.force_drain()
        self.assertEqual(ate('SD_STATUS?'), 'WRITE_ERR')
        self.assertTrue(app.logger.test_running)
        self.assert_calibration(app, uart, scenario)

    def test_sd_failure_allows_queried_measurement_write(self):
        app, uart, scenario = self.fixture('NO_CARD', (
            ScenarioStep.ack_response('AD', AD_RESPONSE),))
        ate = app.execute_ate_line
        self.assertEqual(ate('TEST_START'), 'OK')
        self.assertEqual(ate('INFO_REFRESH'), 'OK')
        token = app.measurements.begin('BATT_CHG', 'A')
        app.measurements.complete(token, b'original\r\n', '+1.85', 'mV')
        self.assertEqual(ate('CAL_WRITE_BATT_CHG A'), 'ERR:CAL_WRITE_NOT_QUERIED')
        self.assertEqual(ate('CAL_MEASUREMENT_BATT_CHG? A'), '1.85')
        self.assertEqual(ate('CAL_WRITE_BATT_CHG A'), '1347.300048828125')
        self.assertEqual(ate('AD_READ_BATT_CHG A'), '1347.300048828125')
        self.assertEqual(scenario.handled_command_count, 2)

    def test_trial_boundary_and_continuous_logging_do_not_allow_calibration(self):
        app, uart, scenario = self.fixture()
        ate = app.execute_ate_line
        for continuous in (False, True):
            if continuous:
                self.assertEqual(ate('LOG_CONT_START'), 'OK')
                self.assertTrue(app.logger.active)
            for command in ('AD_4_A_1.85', 'AD_READ_BATT_CHG A',
                            'AR_READ_BATT_CHG A', 'AR_NF_READ_BATT_CHG A'):
                self.assertEqual(ate(command), 'ERR:CAL_NO_ACTIVE_TRIAL')
        self.assertEqual(uart.tx_log, [])

    def test_sd_failure_preserves_identity_range_busy_and_trial_reset(self):
        app, uart, scenario = self.fixture('NO_CARD', (
            ScenarioStep.ack_response('AD', AD_RESPONSE),))
        ate = app.execute_ate_line
        self.assertEqual(ate('TEST_START'), 'OK')
        for command in ('AD_4_A_1.85', 'AD_READ_BATT_CHG A', 'AR_READ_BATT_CHG A'):
            self.assertEqual(ate(command), 'ERR:CAL_SAMPLE_IDENTITY')
        self.assertEqual(uart.tx_log, [])
        self.assertEqual(ate('INFO_REFRESH'), 'OK')
        self.assertEqual(ate('AD_4_A_0.8070'), 'ERR:AD_WRITE_RANGE')
        app.protocol.busy = True
        self.assertEqual(ate('AD_4_A_1.85'), 'ERR:BUSY')
        self.assertEqual(ate('AR_READ_BATT_CHG A'), 'ERR:BUSY')
        app.protocol.busy = False
        self.assertEqual(scenario.handled_command_count, 1)
        self.assertEqual(ate('AD_4_A_1.85'), '1347.300048828125')
        self.assertEqual(ate('TEST_START'), 'OK')
        app.cache.validate('INFO', {'FW_REV': 'S1.14B', 'UNIT_SERIAL': '000001'}, 'D5')
        self.assertEqual(ate('AD_READ_BATT_CHG A'), 'ERR:AD_CALC_UNAVAILABLE')
        self.assertEqual(scenario.handled_command_count, 2)
