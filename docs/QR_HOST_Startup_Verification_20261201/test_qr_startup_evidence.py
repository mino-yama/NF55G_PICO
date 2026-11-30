"""Case-specific startup evidence. Run without hardware; production sources stay unchanged."""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.main import FixtureApp
from src.mock_nf55g import FakeClock, MockNF55GScenario, MockUART
from tests.test_qr_ss_workflow import QR, OTHER, QRPort, record
from tests.test_runtime_integration import BytePort

class QRStartupEvidence(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.ate, self.qr = BytePort(), QRPort()
        self.nf = MockUART(self.clock, MockNF55GScenario(()))
        self.app = FixtureApp(ate_uart=self.ate, nf55_uart=self.nf, clock=self.clock,
                              qr_transport=self.qr, qr_host_arm=True)
        self.seq = 0
        self.assertEqual(self.command('TEST_START'), 'OK')

    def command(self, text):
        self.ate.tx.clear()
        self.ate.rx.extend(text.encode() + b'\r')
        self.app.service_once()
        self.assertTrue(self.ate.tx.endswith(b'\r'))
        return self.ate.tx.decode().strip()

    def scan(self, timeout=1000):
        result = self.command('QR_SCAN ' + str(timeout))
        self.assertTrue(result.startswith('OK:QR_PENDING:'), result)
        token = result.split(':')[-1]
        host = (token[1:17].upper() + token[-8:]).encode()
        for _ in range(30):
            self.app.service_once()
        return host

    def feed(self, kind, payload):
        self.seq += 1
        self.qr.rx.extend(record(self.seq, payload, kind))

    def accept(self, host, raw=OTHER):
        self.feed(16, host + b'\0')
        self.feed(17, host + raw.encode())
        self.assertEqual(self.command('QR_GET?'), 'OK:QR_GET:' + raw)

    def tearDown(self):
        self.assertEqual(self.nf.tx_log, [], 'Startup/read verification must not send NF55G commands')

    def test_missing_host_times_out_without_resend_then_explicit_scan_recovers(self):
        old = self.scan(100)
        sent = bytes(self.qr.tx)
        self.clock.advance_ms(100)
        self.assertEqual(self.command('QR_GET?'), 'ERR:QR_TIMEOUT')
        for _ in range(20):
            self.app.service_once()
        self.assertEqual(bytes(self.qr.tx), sent)
        new = self.scan()
        self.assertNotEqual(old, new)
        self.feed(16, old + b'\0')
        self.feed(17, old + QR.encode())
        self.assertEqual(self.command('QR_GET?'), 'ERR:QR_ARMING')
        self.accept(new)

    def test_delayed_ack_without_boot_event_succeeds_in_original_deadline(self):
        host = self.scan()
        self.clock.advance_ms(900)
        self.accept(host)
        self.assertEqual(self.clock.ticks_ms(), 900)

    def test_boot_event_during_arming_fails_current_scan_but_next_scan_recovers(self):
        old = self.scan()
        self.feed(1, b'qr-arm-diag-20261126.1')
        self.feed(16, old + b'\0')
        self.feed(17, old + QR.encode())
        self.assertEqual(self.command('QR_GET?'), 'ERR:QR_HOST_RESTART_OR_DISCONNECT')
        self.accept(self.scan())

    def test_timeout_after_partial_arm_is_recoverable_with_fresh_delimited_request(self):
        self.qr.max_write = 1
        result = self.command('QR_SCAN 100')
        self.assertTrue(result.startswith('OK:QR_PENDING:'))
        self.clock.advance_ms(100)
        self.assertEqual(self.command('QR_GET?'), 'ERR:QR_TIMEOUT')
        self.qr.tx.clear()
        self.qr.max_write = 4
        host = self.scan()
        self.assertEqual(bytes(self.qr.tx), b'\nA' + host + b'\n')
        self.accept(host)

    def test_ready_data_invalidated_by_host_restart_and_cannot_be_reused(self):
        self.accept(self.scan(), QR)
        self.assertTrue(self.command('QR_DATA?').startswith('OK:QR_DATA:'))
        self.seq = 0
        self.feed(1, b'qr-arm-diag-20261126.1')
        self.assertEqual(self.command('QR_DATA?'), 'ERR:QR_HOST_RESTART_OR_DISCONNECT')
        self.assertIsNone(self.app.qr_write.raw)
        self.assertFalse(self.app.qr_write.reviewed)
        self.accept(self.scan())

    def test_ack_near_deadline_does_not_extend_read_deadline(self):
        host = self.scan()
        self.clock.advance_ms(999)
        self.feed(16, host + b'\0')
        self.assertEqual(self.command('QR_GET?'), 'ERR:QR_READING')
        self.clock.advance_ms(1)
        self.feed(17, host + QR.encode())
        self.assertEqual(self.command('QR_DATA?'), 'ERR:QR_TIMEOUT')
        self.accept(self.scan())

    def test_same_request_id_late_data_cannot_survive_cancel_or_new_trial(self):
        old = self.scan()
        self.assertEqual(self.command('QR_CANCEL'), 'OK')
        self.feed(16, old + b'\0')
        self.feed(17, old + QR.encode())
        self.assertEqual(self.command('QR_GET?'), 'ERR:QR_IDLE')
        self.assertEqual(self.command('TEST_END'), 'OK')
        self.assertEqual(self.command('TEST_START'), 'OK')
        new = self.scan()
        self.feed(16, old + b'\0')
        self.feed(17, old + QR.encode())
        self.assertEqual(self.command('QR_GET?'), 'ERR:QR_ARMING')
        self.accept(new)

if __name__ == '__main__':
    unittest.main(verbosity=2)
