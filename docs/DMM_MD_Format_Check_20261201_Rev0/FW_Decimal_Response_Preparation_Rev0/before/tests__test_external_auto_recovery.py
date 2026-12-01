"""実HOST Cエンジンで異常後の新ATE要求・一度だけの復旧・遅着拒否を確認する。"""
import unittest
from src.external_instrument_contract import parse_monitor_request, encode_frame
from src.external_instrument_link import ExternalInstrumentLink
from src.external_instrument_relay import RelayError
from src.mock_nf55g import FakeClock
from src.main import FixtureApp
from tests import test_external_instrument_link as native


class AutoRecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        native.NativeRelayLinkTests.setUpClass.__func__(cls)

    @classmethod
    def tearDownClass(cls):
        native.NativeRelayLinkTests.tearDownClass.__func__(cls)

    def setUp(self):
        self.clock = FakeClock()
        self.transport = native.NativeHostTransport(self.lib, self.clock)
        self.transport.auto_ack_transmission = True
        self.transport.reboot_on_reset_ack = True
        self.link = ExternalInstrumentLink(self.transport, self.clock, b'PARENT01',
                                           'BFCF2EDB84B0B37F', auto_recovery=True)
        self.frames = []
        reader = self.transport.frame_reader
        write = self.transport.write
        def capture(data):
            count = write(data)
            self.frames.extend(reader.feed(data[:count]))
            return count
        self.transport.write = capture

    def finish(self, limit=4100):
        for _ in range(limit):
            self.link.poll()
            reply = self.link.take_reply()
            if reply is not None:
                return reply
            self.clock.advance_ms(1)
        self.fail('no bounded response')

    def request(self, command=b'EXT_QUERY 2500 *IDN?'):
        self.link.start(parse_monitor_request(command))
        return self.finish()

    def kinds(self, kind):
        return [f for f in self.frames if f['kind'] == kind]

    def test_latched_parent_and_host_recover_then_send_new_command_once(self):
        self.link.fault = True
        self.lib.test_fail(self.transport.memory)
        self.assertTrue(self.request().startswith('OK:EXT_RX:32:'))
        self.assertFalse(self.link.fault)
        self.assertEqual(len(self.kinds('S')), 1)
        self.assertEqual(len(self.kinds('Q')), 1)
        self.assertEqual(self.transport.commands, [b'*IDN?\r\n'])
        self.assertIn('READY', self.link.recovery_events)

    def test_failed_old_query_is_not_replayed(self):
        self.transport.responses = []
        self.assertEqual(self.request(b'EXT_QUERY 150 MD?'), 'ERR:EXT_TIMEOUT:AMBIGUOUS=1')
        self.assertTrue(self.link.fault)
        # 実HOSTと同じく、旧要求の期限処理を管理通信より先に進める。
        self.clock.advance_ms(20)
        self.lib.test_poll(self.transport.memory, self.clock.ticks_ms())
        self.transport.responses = [b'R3\r\n']
        self.assertEqual(self.request(b'EXT_QUERY 2500 R?'), 'OK:EXT_RX:4:52330D0A')
        self.assertEqual(self.transport.commands, [b'MD?\r\n', b'R?\r\n'])
        self.assertEqual(len(self.kinds('S')), 1)

    def test_missing_host_returns_error_without_reset_loop_or_q(self):
        self.link.fault = True
        self.transport.drop_replies = True
        self.assertEqual(self.request(), 'ERR:EXT_RECOVERY_FAILED:AMBIGUOUS=0')
        self.assertTrue(self.link.fault)
        self.assertEqual(self.transport.commands, [])
        self.assertEqual(len(self.kinds('S')), 0)
        with self.assertRaisesRegex(RelayError, 'RECOVERY_REQUIRED'):
            self.request()

    def test_no_new_boot_keeps_fault_and_original_deadline(self):
        self.link.fault = True
        self.transport.reboot_on_reset_ack = False
        self.assertEqual(self.request(b'EXT_QUERY 350 R?'), 'ERR:EXT_RECOVERY_TIMEOUT:AMBIGUOUS=0')
        self.assertEqual(self.clock.ticks_ms(), 350)
        self.assertTrue(self.link.fault)
        self.assertEqual(len(self.kinds('S')), 1)
        self.assertEqual(self.transport.commands, [])

    def test_reset_ack_loss_uses_new_boot_confirmation_without_second_reset(self):
        self.link.fault = True
        self.transport.drop_kinds.add('K')
        self.assertTrue(self.request().startswith('OK:EXT_RX:32:'))
        self.assertEqual(len(self.kinds('S')), 1)
        self.assertEqual(self.transport.commands, [b'*IDN?\r\n'])

    def test_cancel_during_recovery_leaves_no_pending_or_device_send(self):
        self.link.fault = True
        self.link.start(parse_monitor_request(b'EXT_QUERY 2500 R?'))
        self.link.poll()
        self.link.cancel()
        self.assertEqual(self.link.take_reply(), 'ERR:EXT_CANCELLED:AMBIGUOUS=0')
        self.assertFalse(self.link.busy)
        self.assertEqual(self.transport.commands, [])

    def test_wrong_identity_during_recovery_cannot_send_reset_or_q(self):
        self.link.fault = True
        self.link.expected_chipid = '73AD3A60D10514E9'
        self.assertEqual(self.request(), 'ERR:EXT_RECOVERY_FAILED:AMBIGUOUS=0')
        self.assertEqual(len(self.kinds('S')), 0)
        self.assertEqual(self.transport.commands, [])

    def test_host_fault_is_reported_first_and_recovered_by_next_explicit_request(self):
        self.lib.test_fail(self.transport.memory)
        self.assertEqual(self.request(), 'ERR:EXT_RECOVERY_REQUIRED:AMBIGUOUS=0')
        self.assertEqual(len(self.kinds('S')), 0)
        self.assertTrue(self.request().startswith('OK:EXT_RX:32:'))
        self.assertEqual(len(self.kinds('S')), 1)

    def test_fixture_cal_acquisition_can_recover_without_management_reply_leak(self):
        self.link.fault = True
        self.lib.test_fail(self.transport.memory)
        app = FixtureApp(clock=self.clock, external_link=self.link)
        self.assertEqual(app.execute_ate_line('TEST_START'), 'OK')
        self.transport.responses = [b'F01\r\n', b'INIC1\r\n', b'TRS0\r\n',
                                    b'RN0,00000\r\n', b'00256\r\n', b'00256\r\n',
                                    b'-000.8033E-03\r\n']
        self.assertIsNone(app.execute_ate_line('CAL_MEASURE_BATT_CHG A 4000 MD?'))
        for _ in range(4050):
            app.service_once()
            reply = app.take_external_response()
            if reply is not None:
                break
            self.clock.advance_ms(1)
        self.assertTrue(reply.startswith('OK:CAL_MEASURE:'), reply)
        self.assertIn(':-000.8033E+00:A:', app.execute_ate_line('CAL_MEASUREMENT_BATT_CHG? A'))
        self.assertEqual(self.transport.commands.count(b'MD?\r\n'), 1)
        self.assertEqual(len(self.kinds('S')), 1)


    def test_fresh_boot_not_ready_does_not_release_or_send_q(self):
        self.link.fault = True
        # 実際の新起動直後を模擬し、READYへ遷移しない条件を作る。
        original_drain = self.transport.drain
        def drain():
            original_drain()
            self.lib.test_ready(self.transport.memory, 0)
        self.transport.drain = drain
        self.assertEqual(self.request(b'EXT_QUERY 450 R?'), 'ERR:EXT_RECOVERY_TIMEOUT:AMBIGUOUS=0')
        self.assertTrue(self.link.fault)
        self.assertEqual(self.transport.commands, [])
        self.assertEqual(len(self.kinds('S')), 1)

    def test_late_old_hello_during_confirmation_cannot_send_q(self):
        self.link.fault = True
        self.transport.reboot_on_reset_ack = False
        self.link.start(parse_monitor_request(b'EXT_QUERY 350 R?'))
        for _ in range(25):
            self.link.poll()
            self.clock.advance_ms(1)
        self.transport.rx.extend(encode_frame(b'PARENT01HOSTNONC', 0, 'h', 0, 0,
            b'BFCF2EDB84B0B37F|meter-host-relay-20261123.1|READY'))
        self.assertEqual(self.finish(), 'ERR:EXT_RECOVERY_TIMEOUT:AMBIGUOUS=0')
        self.assertEqual(len(self.kinds('Q')), 0)
        self.assertGreater(self.link.stale_frames, 0)

    def test_short_deadline_never_sends_q_after_expiry(self):
        self.link.fault = True
        self.link.start(parse_monitor_request(b'EXT_QUERY 1 R?'))
        self.clock.advance_ms(1)
        self.assertEqual(self.finish(), 'ERR:EXT_RECOVERY_TIMEOUT:AMBIGUOUS=0')
        self.assertEqual(self.frames, [])
        self.assertFalse(self.link.busy)


    def test_uart_failure_between_confirmation_queries_returns_error(self):
        self.link.fault = True
        self.transport.reboot_on_reset_ack = False
        self.link.start(parse_monitor_request(b'EXT_QUERY 500 R?'))
        for _ in range(20):
            self.link.poll()
            self.clock.advance_ms(1)
        self.assertIsNotNone(self.link._recovery)
        self.assertIsNone(self.link._management)
        self.transport.take_error = lambda: 'UART'
        self.assertEqual(self.finish(), 'ERR:EXT_RECOVERY_FAILED:AMBIGUOUS=0')
        self.assertTrue(self.link.fault)
        self.assertFalse(self.link.busy)
        self.assertEqual(self.transport.commands, [])

    def test_old_response_after_reboot_cannot_become_new_measurement(self):
        self.link.fault = True
        self.transport.rx.extend(encode_frame(b'PARENT01HOSTNONC', 1, 'R', 1, 2500,
                                              b'+999.9999E-03\r\n'))
        self.assertTrue(self.request().startswith('OK:EXT_RX:32:'))
        self.assertGreater(self.link.stale_frames, 0)
        self.assertEqual(self.transport.commands, [b'*IDN?\r\n'])


    def test_manual_reset_not_ready_then_auto_waits_without_second_reset(self):
        self.link.fault = True
        manage = lambda op: native.NativeRelayLinkTests.run_management(self, op)
        self.assertTrue(manage('RESET').startswith('OK:HOST_RESET_ACCEPTED:'))
        self.lib.test_ready(self.transport.memory, 0)
        self.assertTrue(manage('INFO').endswith(':NOT_READY'))
        self.assertTrue(self.link.fault)
        self.assertIsNotNone(self.link._verified_nonce)
        self.lib.test_ready(self.transport.memory, 1)
        self.assertTrue(self.request().startswith('OK:EXT_RX:32:'))
        self.assertEqual(len(self.kinds('S')), 1)

    def test_plain_ready_info_without_fresh_reset_does_not_clear_fault(self):
        self.link.fault = True
        reply = native.NativeRelayLinkTests.run_management(self, 'INFO')
        self.assertTrue(reply.endswith(':READY'))
        self.assertTrue(self.link.fault)
        self.assertIsNone(self.link._verified_nonce)


if __name__ == '__main__':
    unittest.main()
