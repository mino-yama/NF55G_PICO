"""実機を操作せず、セット反復・失敗停止・UART境界を確認する。"""
from contextlib import redirect_stdout
import datetime as dt
import io
import unittest
from unittest.mock import patch

import run_integration_endurance_20261128 as run


def envelope(value):
    raw = (value + '\r\n').encode('ascii')
    return f'OK:EXT_RX:{len(raw)}:{raw.hex().upper()}'


class MockLink:
    def __init__(self, fail=None, timeout=False, mismatch=False):
        self.commands = []
        self.synchronized = True
        self.fail, self.timeout, self.mismatch = fail, timeout, mismatch
        self.erp = ('0', '1')

    def idle_check(self):
        pass

    def exchange(self, command, event):
        self.commands.append(command)
        if command == self.fail:
            if self.timeout:
                self.synchronized = False
                raise TimeoutError('simulated PC timeout')
            return 'ERR:RESP_TIMEOUT'
        if command.startswith('ERP_SET_'):
            self.erp = tuple(command[-3:].split('_'))
        fixed = {'*IDN?': 'NF55G_PICO_FIXTURE,Rev.0',
                 'PICO_SELF_CHECK?': 'OK:ATE_UART=OK;NF55_UART=OK;RTC=OK;LOGGER=OK;TEST_LOGGER=OK;TEST_LOG_DROP=OK',
                 'SD_STATUS?': 'OK', 'LOG_DROP_COUNT?': '0', 'RTC_CHECK?': 'OK',
                 'COMM_STATUS?': 'OK:state=IDLE', 'RETRY_COUNT?': 'OK:cmd=1,rsp=0',
                 'RTC_DATETIME?': '20261128_120000', 'NF55_DATETIME?': '20261128_120000',
                 'NF55_DATE?': '20261128', 'NF55_TIME?': '120000'}
        if command in fixed:
            return fixed[command]
        if command == 'BURST?':
            return '1' if self.mismatch and self.erp == ('0', '0') else self.erp[0]
        if command == 'PS_OFF_CHARGE?':
            return self.erp[1]
        if command.startswith('EXT_QUERY '):
            query = command.split(' ', 2)[2]
            return envelope({'F?': 'F01', 'INIC?': 'INIC1', 'TRS?': 'TRS0',
                             'H?': 'H0', 'R?': 'R3', 'MD?': '+40.000E-03'}[query])
        if command.endswith('?'):
            return '1'
        return 'OK'


class RunnerTest(unittest.TestCase):
    def simulate(self, link=None, count=10, clear='CLEAR_POWER'):
        link = link or MockLink()
        waits = []
        output = io.StringIO()
        runner = run.Runner(link, output, clear, count=count, sleep=waits.append,
                            now=lambda: dt.datetime(2026, 11, 28, 12, tzinfo=run.JST))
        with redirect_stdout(io.StringIO()):
            result = runner.run()
        return result, link.commands, waits, output.getvalue()

    def test_ten_sets_nine_waits_and_reference_voltage(self):
        result, commands, waits, log = self.simulate()
        self.assertEqual(result['status'], 'SEQUENCE_COMPLETE')
        self.assertEqual(result['completed_sets'], 10)
        self.assertEqual(waits.count(60), 9)
        self.assertEqual(commands.count('TEST_START'), 10)
        self.assertEqual(commands.count('TEST_END'), 10)
        self.assertEqual(run.Decimal(result['measurements'][0]['millivolts']), run.Decimal('40'))
        self.assertEqual(commands.count('ERP_SET_0_1'), 20)  # 元値復元も含む
        self.assertTrue(result['erp_restored'])
        self.assertNotIn('D2?', commands)
        self.assertNotIn('D3?', commands)
        self.assertNotIn('D4_MAINT_READ', commands)
        self.assertFalse(any(c.startswith(('AD_', 'AR_', 'CAL_', 'QR_', 'FU', 'FW_UPDATE')) for c in commands))
        self.assertIn('OK:cmd=1,rsp=0', log)
        for i, command in enumerate(commands):
            if command == 'CLEAR_POWER':
                self.assertEqual(commands[i+2:i+5], ['CLEAR_LOG', 'RETRY_COUNT?', 'TEST_END'])

    def test_terminal_nf_timeout_closes_test_without_clear_or_retry(self):
        result, commands, waits, log = self.simulate(MockLink('D2_REFRESH'))
        self.assertEqual(result['status'], 'STOPPED')
        self.assertEqual(result['failed_command'], 'D2_REFRESH')
        self.assertEqual(commands[-2:], ['D2_REFRESH', 'TEST_END'])
        self.assertEqual(commands.count('D2_REFRESH'), 1)
        self.assertNotIn('CLEAR_POWER', commands)
        self.assertNotIn(60, waits)
        self.assertIn('ERR:RESP_TIMEOUT', log)

    def test_pc_timeout_sends_nothing_more(self):
        result, commands, _, _ = self.simulate(MockLink('D2_REFRESH', timeout=True))
        self.assertEqual(commands[-1], 'D2_REFRESH')
        self.assertTrue(result['test_may_be_active'])
        self.assertEqual(result['completed_sets'], 0)

    def test_start_timeout_and_end_timeout_never_repeated(self):
        for command in ('TEST_START', 'TEST_END'):
            result, commands, _, _ = self.simulate(MockLink(command, timeout=True))
            self.assertEqual(commands[-1], command)
            self.assertEqual(commands.count(command), 1)
            self.assertTrue(result['test_may_be_active'])

    def test_invalid_status_stops_before_d2(self):
        link = MockLink()
        original = link.exchange
        def exchange(command, event):
            if command == 'PS_ON?':
                link.commands.append(command)
                return '2'
            return original(command, event)
        link.exchange = exchange
        result, commands, _, _ = self.simulate(link)
        self.assertEqual(result['status'], 'STOPPED')
        self.assertNotIn('D2_REFRESH', commands)

    def test_bad_erp_readback_stops_and_does_not_blindly_restore(self):
        result, commands, _, _ = self.simulate(MockLink(mismatch=True))
        self.assertEqual(result['status'], 'STOPPED')
        self.assertFalse(result['erp_restored'])
        self.assertEqual(commands[-1], 'TEST_END')
        self.assertNotIn('CLEAR_POWER', commands)

    def test_missing_clear_selection_sends_nothing(self):
        result, commands, _, _ = self.simulate(clear=None)
        self.assertEqual(result['status'], 'STOPPED')
        self.assertEqual(commands, [])

    def test_log_ng_after_end_does_not_repeat_end(self):
        link = MockLink()
        original = link.exchange
        def exchange(command, event):
            if command == 'PICO_SELF_CHECK?' and 'TEST_END' in link.commands:
                link.commands.append(command)
                return 'NG:TEST_LOGGER=WRITE_ERR'
            return original(command, event)
        link.exchange = exchange
        result, commands, waits, _ = self.simulate(link)
        self.assertEqual(result['completed_sets'], 0)
        self.assertEqual(commands.count('TEST_END'), 1)
        self.assertNotIn(60, waits)

    def test_preview_does_not_import_serial(self):
        with patch.dict('sys.modules', {'serial': None}), redirect_stdout(io.StringIO()):
            self.assertEqual(run.main([]), 0)

    def test_meter_bad_length_and_overload_rejected(self):
        with self.assertRaises(run.TrialError):
            run.decode_meter('OK:EXT_RX:20:30')
        link = MockLink()
        original = link.exchange
        def exchange(command, event):
            if command.endswith(' MD?'):
                link.commands.append(command)
                return envelope('OL')
            return original(command, event)
        link.exchange = exchange
        result, commands, _, _ = self.simulate(link)
        self.assertEqual(result['status'], 'STOPPED')
        self.assertNotIn('ERP_SET_0_0', commands)


class WireTest(unittest.TestCase):
    class Port:
        def __init__(self, raw):
            self.raw = bytearray(raw)
            self.writes = []
        @property
        def in_waiting(self):
            return len(self.raw)
        def write(self, tx):
            self.writes.append(tx)
            return len(tx)
        def read(self, size):
            value = bytes(self.raw[:size])
            del self.raw[:size]
            return value

    def test_fragmented_response_and_extra_line_detection(self):
        port = self.Port(b'OK\rEXTRA\r')
        link = run.AteLink(port)
        event = {}
        self.assertEqual(link.exchange('TEST_START', event), 'OK')
        self.assertEqual(port.writes, [b'TEST_START\r'])
        with self.assertRaises(run.TrialError):
            link.idle_check()
        self.assertFalse(link.synchronized)

    def test_timeout_keeps_partial_raw_and_disables_cleanup(self):
        link = run.AteLink(self.Port(b'partial'), timeout=0.001)
        event = {}
        with self.assertRaises(TimeoutError):
            link.exchange('DATA_REFRESH', event)
        self.assertFalse(link.synchronized)
        self.assertEqual(bytes.fromhex(event['raw_hex']), b'partial')


if __name__ == '__main__':
    unittest.main()
