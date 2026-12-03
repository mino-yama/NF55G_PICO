"""AR_READの実NF55G読出しと丸めない小数点付きATE返却を確認する。"""
import unittest
from src import config
from src.main import FixtureApp
from src.frame import build_frame
from src.calibration_write import ar_reference_reply
from src.mock_nf55g import FakeClock, MockUART, MockNF55GScenario, ScenarioStep
from tests.test_runtime_integration import BytePort


class ARProductReadTests(unittest.TestCase):
    def fixture(self, *steps, enabled=True):
        clock = FakeClock()
        scenario = MockNF55GScenario(steps)
        nf = MockUART(clock=clock, scenario=scenario)
        ate = BytePort(max_write=1)
        app = FixtureApp(nf55_uart=nf, ate_uart=ate, clock=clock, calibration_sample_enabled=enabled)
        self.assertEqual(app.execute_ate_line('TEST_START'), 'OK')
        app.cache.validate('INFO', {'FW_REV':'S1.14B','UNIT_SERIAL':'000001'}, 'D5')
        return app, ate, nf, scenario

    def ask(self, app, ate, command):
        start = len(ate.tx)
        ate.rx.extend(command.encode() + b'\r')
        for _ in range(1000):
            app.service_once()
            app.clock.advance_ms(1)
            wire = bytes(ate.tx[start:])
            if wire.endswith(b'\r'):
                return wire
        self.fail('No ATE result')

    def test_read_without_ad_sends_ar_and_returns_numeric_cr(self):
        app, ate, nf, scenario = self.fixture(ScenarioStep.ack_response('AR', b'0003D00000002A'*10))
        self.assertEqual(self.ask(app, ate, 'AR_READ_DISCHG_I B'), b'42.0\r')
        self.assertEqual(nf.tx_log.count(build_frame('AR')), 1)
        self.assertEqual(scenario.handled_command_count, 1)
        self.assertIsNone(app.cache.get('AR'))

    def test_all_ten_points_select_ref_not_adc(self):
        data = b''.join(('{:06X}{:08X}'.format(1000+i, 10+i)).encode() for i in range(10))
        for i, target in enumerate(('DISCHG_I','BATT_V','ACDC12V_V','BATT_CHG','12VOUT_V')):
            for j, point in enumerate(('A','B')):
                app, ate, nf, scenario = self.fixture(ScenarioStep.ack_response('AR', data))
                self.assertEqual(app.execute_ate_line('AR_READ_'+target+' '+point), str(10+i*2+j)+'.0')
                self.assertEqual(scenario.handled_command_count, 1)

    def test_repeated_requests_fetch_new_product_values(self):
        app, ate, nf, scenario = self.fixture(ScenarioStep.ack_response('AR', b'00000100000001'*10), ScenarioStep.ack_response('AR', b'00000100000002'*10))
        self.assertEqual(app.execute_ate_line('AR_READ_BATT_CHG A'), '1.0')
        self.assertEqual(app.execute_ate_line('AR_READ_BATT_CHG A'), '2.0')
        self.assertEqual(nf.tx_log.count(build_frame('AR')), 2)

    def test_never_substitutes_ad_calc_for_ar_ref(self):
        app, ate, nf, scenario = self.fixture(ScenarioStep.ack_response('AD', b'420003D1444983FB'), ScenarioStep.ack_response('AR', b'0003D100000000'*10))
        self.assertEqual(app.execute_ate_line('AD_4_B_0.8094'), '806.06219482421875')
        self.assertEqual(app.execute_ate_line('AR_READ_BATT_CHG B'), '0.0')

    def test_range_rejected_ad_does_not_block_explicit_ar(self):
        app, ate, nf, scenario = self.fixture(ScenarioStep.ack_response('AR', b'00000100000001'*10))
        self.assertEqual(app.execute_ate_line('AD_1_B_0.5254'), 'ERR:AD_WRITE_RANGE')
        self.assertEqual(app.execute_ate_line('AR_READ_DISCHG_I B'), '1.0')
        self.assertEqual(scenario.handled_command_count, 1)

    def test_timeout_never_returns_previous_value_or_retries(self):
        app, ate, nf, scenario = self.fixture(ScenarioStep.ack_response('AR', b'00000100000001'*10), ScenarioStep.resp_timeout())
        self.assertEqual(app.execute_ate_line('AR_READ_BATT_CHG A'), '1.0')
        self.assertEqual(app.execute_ate_line('AR_READ_BATT_CHG A'), 'ERR:AR_READ_TIMEOUT')
        self.assertEqual(nf.tx_log.count(build_frame('AR')), 2)
        self.assertIsNone(app.cache.get('AR'))

    def test_invalid_selected_ref_returns_error(self):
        app, ate, nf, scenario = self.fixture(ScenarioStep.ack_response('AR', b'00000100000G01'+b'00000100000001'*9))
        self.assertEqual(app.execute_ate_line('AR_READ_DISCHG_I A'), 'ERR:AR_READ_RESPONSE')

    def test_uint32_exact_without_float_rounding(self):
        for raw, expected in [('00000000','0.0'),('00abcdef','11259375.0'),('FFFFFFFF','4294967295.0')]:
            self.assertEqual(ar_reference_reply(raw, decimal=True), expected)

    def test_trial_identity_disabled_and_target_guards_send_nothing(self):
        app, ate, nf, scenario = self.fixture()
        self.assertEqual(app.execute_ate_line('AR_READ_UNKNOWN A'), 'ERR:AR_READ_TARGET')
        app.cache.invalidate('INFO')
        self.assertEqual(app.execute_ate_line('AR_READ_BATT_CHG A'), 'ERR:CAL_SAMPLE_IDENTITY')
        self.assertEqual(app.execute_ate_line('TEST_END'), 'OK')
        self.assertEqual(app.execute_ate_line('AR_READ_BATT_CHG A'), 'ERR:CAL_NO_ACTIVE_TRIAL')
        self.assertEqual(nf.tx_log, [])
        app, ate, nf, scenario = self.fixture(enabled=False)
        self.assertEqual(app.execute_ate_line('AR_READ_BATT_CHG A'), 'ERR:CAL_READBACK_DISABLED')
        self.assertEqual(nf.tx_log, [])

    def test_diagnostic_alias_keeps_old_integer_format(self):
        app, ate, nf, scenario = self.fixture(ScenarioStep.ack_response('AR', b'00000100000001'*10))
        self.assertEqual(app.execute_ate_line('AR_NF_READ_BATT_CHG A'), '1')

    def test_log_identifies_product_ar_and_preserves_adc_raw(self):
        app, ate, nf, scenario = self.fixture(ScenarioStep.ack_response('AR', b'0003CD0000002A'*10))
        app.execute_ate_line('AR_READ_BATT_CHG B')
        rows = str(app.logger.queue)
        for text in ('source=NF55G_AR_RESPONSE','ADC=973;REF_RAW=0000002A','AR_READ'):
            self.assertIn(text, rows)
        self.assertNotIn('CALC_REFERENCE', rows)

    def test_ar_ack_relative_deadline_is_unchanged(self):
        self.assertEqual(config.T2_AR_MS, 100)
        for delay, expected in [(119,'1.0'),(121,'ERR:AR_READ_TIMEOUT')]:
            app, ate, nf, scenario = self.fixture(ScenarioStep.ack_response('AR', b'00000100000001'*10, ack_delay_ms=20, response_delay_ms=delay))
            self.assertEqual(app.execute_ate_line('AR_READ_BATT_CHG A'), expected)
            self.assertEqual(nf.tx_log.count(build_frame('AR')), 1)


if __name__ == '__main__':
    unittest.main()
