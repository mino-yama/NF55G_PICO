"""ATEへ送る実バイト列と、精度・ログ・Cacheの分離を確認する。"""
import unittest
from decimal import Decimal
from src.calibration_acquisition import decimal_response, measurement_detail, acquisition_id
from src.calibration_measurement import MeasurementError
from src.main import FixtureApp
from src.mock_nf55g import MockUART, FakeClock


class DecimalResponseTests(unittest.TestCase):
    def test_exact_expansion_preserves_sign_and_precision_without_exponent(self):
        cases = (('-000.8033E+00', '-0.8033'), ('+044.0123E+00', '44.0123'),
                 ('+001.8500E+00', '1.8500'), ('+09.62123E+03', '9621.23'),
                 ('-001.8500E-03', '-0.0018500'), ('+08.1268E+00', '8.1268'),
                 ('12', '12.0'), ('+00012', '12.0'), ('-0', '-0.0'),
                 ('-000.0000E+00', '-0.0000'), ('+.5', '0.5'),
                 ('12.', '12.0'), ('1E+3', '1000.0'), ('1e-3', '0.001'))
        for source, expected in cases:
            with self.subTest(source=source):
                actual = decimal_response(source)
                self.assertEqual(actual, expected)
                self.assertEqual(Decimal(source), Decimal(actual))
                self.assertRegex(actual, r'^-?[0-9]+[.][0-9]+$')

    def test_invalid_and_oversized_values_never_turn_into_numeric_success(self):
        for value in ('OL', 'NaN', 'Inf', '1:V', '1 A', '1\r', '1e999999', '', None,
                      '1' * 65):
            with self.subTest(value=value), self.assertRaises(MeasurementError):
                decimal_response(value)

    def test_six_queries_send_only_ascii_decimal_and_terminator(self):
        clock = FakeClock()
        ate = MockUART(clock=clock)
        app = FixtureApp(ate_uart=ate, clock=clock)
        self.assertEqual(app.execute_ate_line('TEST_START'), 'OK')
        for target, unit in (('BATT_CHG', 'mV'), ('DISCHG_I', 'mV'), ('BATT_V', 'V')):
            for point in ('A', 'B'):
                token = app.measurements.begin(target, point)
                raw = b'-000.8033E-03\r\n'
                self.assertTrue(app.measurements.complete(token, raw, '-000.8033E+00', unit))
                before = app.measurements.get(token)
                for command in (f'CAL_MEASUREMENT_{target}? {point}',
                                'CAL_MEASUREMENT? ' + acquisition_id(token)):
                    start = len(ate.tx_log)
                    ate.enqueue_rx(command.encode() + b'\r\n')
                    for _ in range(10):
                        app.service_once()
                    wire = b''.join(ate.tx_log[start:])
                    self.assertEqual(wire, b'0.8033\r')
                    self.assertNotIn(acquisition_id(token).encode(), wire)
                    self.assertEqual(app.measurements.get(token), before)
                detail = measurement_detail(app.measurements, token)
                self.assertIn(acquisition_id(token), detail)
                self.assertIn(raw.hex().upper(), detail)
                self.assertEqual(app.measurements.get(token), before)

    def test_invalid_cache_query_remains_error_and_sends_no_number(self):
        app = FixtureApp()
        app.execute_ate_line('TEST_START')
        self.assertEqual(app.execute_ate_line('CAL_MEASUREMENT_BATT_CHG? A'),
                         'ERR:CAL_MEASUREMENT_INVALID')


    def test_md_acquisition_and_query_wire_have_no_id_or_units_but_log_keeps_detail(self):
        from tests.test_calibration_acquisition import ScriptedLink
        clock = FakeClock()
        ate = MockUART(clock=clock)
        raw = b'-000.8086E-03\r\n'
        answers = (b'F01\r\n', b'INIC1\r\n', b'TRS0\r\n', b'RN0,00000\r\n',
                   b'00256\r\n', b'00256\r\n', raw)
        link = ScriptedLink(clock, [(0, answer) for answer in answers])
        app = FixtureApp(ate_uart=ate, external_link=link, clock=clock)
        records = []
        original_log = app.logger.log
        def capture(*args, **kwargs):
            records.append(dict(kwargs))
            return original_log(*args, **kwargs)
        app.logger.log = capture
        self.assertEqual(app.execute_ate_line('TEST_START'), 'OK')
        ate.enqueue_rx(b'CAL_MEASURE_BATT_CHG A 4000 MD?\r\n')
        for _ in range(500):
            app.service_once()
            if ate.tx_log:
                break
            clock.advance_ms(1)
        self.assertEqual(b''.join(ate.tx_log), b'0.8086\r')
        token = app.measurements.latest_token('BATT_CHG', 'A')
        acquired = [r for r in records if r.get('category') == 'CAL' and r.get('event') == 'ACQUIRED']
        self.assertEqual(len(acquired), 1)
        self.assertIn(acquisition_id(token), acquired[0]['detail'])
        self.assertIn(raw.hex().upper(), acquired[0]['detail'])
        self.assertIn('-000.8086E+00:mV:-000.8086E+00:A:', acquired[0]['detail'])
        tx = [r for r in records if r.get('category') == 'ATE' and r.get('direction') == 'TX']
        self.assertEqual(tx[-1]['result'], '0.8086')
        before = list(link.requests)
        ate.tx_log.clear()
        ate.enqueue_rx(b'CAL_MEASUREMENT_BATT_CHG? A\r\n')
        for _ in range(10):
            app.service_once()
        self.assertEqual(b''.join(ate.tx_log), b'0.8086\r')
        self.assertEqual(link.requests, before)
        self.assertEqual(app.measurements.get(token)['raw'], raw)


    def test_absolute_query_keeps_zero_precision_and_signed_internal_cache(self):
        app = FixtureApp()
        app.execute_ate_line('TEST_START')
        for source, expected in (('-000.0000E+00', '0.0000'), ('-001.8500E+00', '1.8500'),
                                 ('-1.8500E-03', '0.0018500'), ('+12', '12.0')):
            token=app.measurements.begin('BATT_CHG','A')
            app.measurements.complete(token,b'signed raw',source,'mV')
            before=app.measurements.get(token)
            self.assertEqual(app.execute_ate_line('CAL_MEASUREMENT_BATT_CHG? A'),expected)
            self.assertEqual(app.execute_ate_line('CAL_MEASUREMENT? '+acquisition_id(token)),expected)
            self.assertEqual(app.measurements.get(token),before)
            self.assertIn(source,measurement_detail(app.measurements,token))


if __name__ == '__main__':
    unittest.main()
