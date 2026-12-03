"""ADU/BBU設定を明示SSへ渡し、設定不良・照会後差替えでは送信値を変えない。"""
import types
import unittest
from unittest.mock import patch
from src import qr_write_session as session
from src.mock_nf55g import ScenarioStep
from tests import test_qr_ss_workflow as flow


class ManufacturingParametersTests(unittest.TestCase):
    def settings(self, **changes):
        values = dict(SETTINGS_REV='test-rev', ADU_REV='A03 ', ADU_LOT='2610',
                      ADU_SRL='000832', BBU_REV='B02.', BBU_LOT='2601', BBU_SRL='999999')
        values.update(changes)
        return types.SimpleNamespace(**values)

    def test_default_values_fill_all_six_fields_and_preserve_fw_and_reserved(self):
        data = session.serial_data_from_qr(flow.QR)
        self.assertEqual(len(data), 50)
        self.assertEqual(data[:6], b'FFFFFF')
        self.assertEqual(data[6:20], b'A1. 2601000001')
        for start, end in ((20, 24), (24, 28), (28, 34), (34, 38), (38, 42), (42, 48)):
            self.assertEqual(data[start:end], b'0' * (end - start))
        self.assertEqual(data[48:], b'FF')

    def test_custom_values_review_send_and_explicit_d5_queries(self):
        settings = self.settings()
        with patch.object(session, 'manufacturing_parameters', settings):
            expected = b'FFFFFFA1. 2601000001A03 2610000832B02.2601999999FF'
            self.assertEqual(session.serial_data_from_qr(flow.QR), expected)
            d5 = b'S1.14B' + expected[6:48] + b'00' + b'0' * 50
            helper = flow.QRSSWorkflowTests()
            app, uart, qr, _ = helper.make([ScenarioStep.ack_response('SS'),
                                          ScenarioStep.ack_response('D5', d5)])
            token = helper.acquire(app, qr)
            self.assertEqual(helper.review(app, token), expected)
            self.assertEqual(helper.frames(uart), [])
            self.assertEqual(app.execute_ate_line('QR_WRITE ' + token), 'OK:QR_WRITE:' + token)
            self.assertEqual([frame.cmd for frame in helper.frames(uart)], ['SS'])
            self.assertEqual(helper.frames(uart)[0].data, expected)
            self.assertEqual(app.execute_ate_line('ADU_REV?'), 'ERR:CACHE_INVALID')
            self.assertEqual(app.execute_ate_line('INFO_REFRESH'), 'OK')
            for name, value in (('ADU_REV', 'A03 '), ('ADU_LOT', '2610'), ('ADU_SERIAL', '000832'),
                                ('BBU_REV', 'B02.'), ('BBU_LOT', '2601'), ('BBU_SERIAL', '999999')):
                self.assertEqual(app.execute_ate_line(name + '?'), value)

    def test_reviewed_snapshot_does_not_change_when_settings_change(self):
        settings = self.settings()
        with patch.object(session, 'manufacturing_parameters', settings):
            helper = flow.QRSSWorkflowTests()
            app, uart, qr, _ = helper.make([ScenarioStep.ack_response('SS')])
            token = helper.acquire(app, qr)
            reviewed = helper.review(app, token)
            settings.ADU_SRL = '123456'
            settings.BBU_REV = 'C01 '
            self.assertEqual(app.execute_ate_line('QR_WRITE ' + token), 'OK:QR_WRITE:' + token)
            self.assertEqual(helper.frames(uart)[0].data, reviewed)

    def test_invalid_setting_rejects_qr_without_product_transmission(self):
        cases = (('ADU_REV', 'A03'), ('ADU_REV', 'FFFF'), ('ADU_REV', '    '),
                 ('ADU_REV', 'Ａ０３ '), ('ADU_LOT', '26\n1'), ('BBU_LOT', 'FFFF'),
                 ('BBU_LOT', 2601), ('ADU_SRL', '00832'), ('ADU_SRL', '1000000'),
                 ('BBU_SRL', 'ABC123'), ('BBU_SRL', '１２３４５６'), ('SETTINGS_REV', ''))
        for key, value in cases:
            with self.subTest(key=key, value=value), patch.object(session, 'manufacturing_parameters', self.settings(**{key:value})):
                helper = flow.QRSSWorkflowTests()
                app, uart, qr, _ = helper.make()
                token = helper.acquire(app, qr)
                self.assertEqual(app.qr_write.state, 'ERROR')
                self.assertIn('MANUFACTURING_SETTINGS', app.execute_ate_line('QR_WRITE ' + token))
                self.assertEqual(helper.frames(uart), [])

    def test_missing_module_or_field_rejects_without_fallback(self):
        settings = self.settings()
        del settings.ADU_SRL
        for value in (None, settings):
            with patch.object(session, 'manufacturing_parameters', value):
                with self.assertRaisesRegex(session.QRWriteError, 'MANUFACTURING_SETTINGS'):
                    session.serial_data_from_qr(flow.QR)

    def test_serial_all_six_digit_endpoints_keep_leading_zeros(self):
        for value in ('000000', '000001', '000832', '999999'):
            with patch.object(session, 'manufacturing_parameters', self.settings(ADU_SRL=value, BBU_SRL=value)):
                data = session.serial_data_from_qr(flow.QR)
                self.assertEqual(data[28:34], value.encode())
                self.assertEqual(data[42:48], value.encode())
