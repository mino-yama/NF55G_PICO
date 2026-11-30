"""固定文字列のATE指令で直前QRを扱い、失効と書込み条件を維持する。"""
import unittest
from src.command_parser import parse_ate_command, ParseError
from src.frame import parse_frame
from src.main import FixtureApp
from src.mock_nf55g import FakeClock, MockUART, MockNF55GScenario, ScenarioStep
from tests.test_qr_ss_workflow import QR, OTHER, QRPort, record, serial_data_from_qr
from tests.test_runtime_integration import BytePort


class QRLatestATETests(unittest.TestCase):
    def setup_app(self, steps=(), arm=False):
        self.clock=FakeClock();self.ate=BytePort();self.qr=QRPort()
        self.uart=MockUART(self.clock,MockNF55GScenario(steps))
        self.app=FixtureApp(ate_uart=self.ate,nf55_uart=self.uart,clock=self.clock,
                            qr_transport=self.qr,qr_host_arm=arm)
        self.assertEqual(self.command('TEST_START'),'OK')

    def command(self, text):
        self.ate.tx.clear();self.ate.rx.extend(text.encode()+b'\r')
        self.app.service_once()
        self.assertTrue(self.ate.tx.endswith(b'\r'),self.ate.tx)
        return self.ate.tx.decode().rstrip('\r')

    def acquire(self, raw=QR, sequence=1, timeout=10000):
        response=self.command('QR_SCAN '+str(timeout))
        self.assertTrue(response.startswith(('OK:QR_ARMED:', 'OK:QR_PENDING:')),response)
        self.qr.rx.extend(record(sequence,raw));self.app.service_once()
        return response.split(':')[-1]

    def frames(self):return [parse_frame(raw) for raw in self.uart.tx_log if raw.startswith(b'\x02')]

    def test_no_id_parser_accepts_three_fixed_commands(self):
        for command in ('QR_GET?','QR_DATA?','QR_WRITE'):
            parsed=parse_ate_command(command)
            self.assertIsNone(parsed.payload)
            self.assertEqual(parsed.category,'QR_WRITE_SESSION')
        for command in ('QR_GET? invalid','QR_DATA? Q1 extra','QR_WRITE Q1 extra'):
            with self.assertRaises(ParseError):parse_ate_command(command)

    def test_no_id_get_review_write_ss_d5_and_no_duplicate_write(self):
        data=serial_data_from_qr(QR)
        d5=b'S1.14B'+data[6:20]+b'0'*80
        self.setup_app([ScenarioStep.ack_response('SS'),ScenarioStep.ack_response('D5',d5)])
        token=self.acquire()
        self.assertEqual(self.command('QR_GET?'),'OK:QR_GET:'+QR)
        self.assertEqual(self.command('QR_DATA?'),'OK:QR_DATA:'+data.hex())
        for name in ('DATA','STATUS','INFO'):self.app.cache.validate(name,{},'TEST')
        self.assertEqual(self.command('QR_WRITE'),'OK:QR_WRITE')
        self.assertFalse(self.app.cache.is_valid('DATA'));self.assertFalse(self.app.cache.is_valid('INFO'))
        self.assertTrue(self.app.cache.is_valid('STATUS'))
        self.assertEqual(self.command('QR_WRITE'),'ERR:QR_CONSUMED')
        self.assertEqual([f.cmd for f in self.frames()],['SS'])
        self.assertEqual(self.frames()[0].data,data)
        self.assertEqual(self.command('INFO_REFRESH'),'OK')
        self.assertEqual(self.command('UNIT_REV?'),'A1. ')
        self.assertEqual(self.command('UNIT_SERIAL?'),'000001')
        writes=[r for r in self.app.logger.queue if 'acquisition_id='+token in str(r)]
        self.assertTrue(writes,'Internal acquisition ID remains in WRITE log')

    def test_no_id_write_requires_data_query_not_just_raw_get(self):
        self.setup_app();self.acquire()
        self.assertEqual(self.command('QR_GET?'),'OK:QR_GET:'+QR)
        self.assertEqual(self.command('QR_WRITE'),'ERR:QR_NOT_REVIEWED')
        self.assertEqual(self.frames(),[])

    def test_new_scan_uses_new_result_and_clears_previous_review(self):
        self.setup_app([ScenarioStep.ack_response('SS')])
        old=self.acquire();self.command('QR_DATA?')
        self.command('QR_SCAN 10000')
        self.assertEqual(self.command('QR_DATA?'),'ERR:QR_READING')
        self.qr.rx.extend(record(2,OTHER));self.app.service_once()
        self.assertEqual(self.command('QR_WRITE'),'ERR:QR_NOT_REVIEWED')
        self.assertEqual(self.command('QR_GET?'),'OK:QR_GET:'+OTHER)
        self.assertEqual(self.command('QR_GET? '+old),'ERR:QR_STALE_ID')
        self.assertEqual(self.command('QR_DATA?'),'OK:QR_DATA:'+serial_data_from_qr(OTHER).hex())
        self.assertEqual(self.command('QR_WRITE'),'OK:QR_WRITE')
        self.assertEqual(self.frames()[0].data,serial_data_from_qr(OTHER))

    def test_cancel_end_and_new_trial_cannot_reuse_latest(self):
        for ending in ('QR_CANCEL','TEST_END','TEST_START'):
            with self.subTest(ending=ending):
                self.setup_app();self.acquire();self.command('QR_DATA?')
                self.assertEqual(self.command(ending),'OK')
                expected='ERR:QR_NO_TRIAL' if ending=='TEST_END' else 'ERR:QR_IDLE'
                self.assertEqual(self.command('QR_GET?'),expected)
                self.assertEqual(self.command('QR_WRITE'),expected)
                self.assertEqual(self.frames(),[])

    def test_read_timeout_never_uses_old_latest(self):
        self.setup_app();self.command('QR_SCAN 100')
        self.clock.sleep_ms(101)
        self.qr.rx.extend(record(1));self.app.service_once()
        self.assertEqual(self.command('QR_DATA?'),'ERR:QR_TIMEOUT')
        self.assertEqual(self.command('QR_WRITE'),'ERR:QR_TIMEOUT')
        self.assertEqual(self.frames(),[])

    def test_no_product_and_busy_keep_untransmitted_current_result(self):
        self.setup_app();self.acquire();self.command('QR_DATA?')
        self.app._external_pending=True
        self.assertEqual(self.app.execute_ate_line('QR_WRITE'),'ERR:BUSY')
        self.app._external_pending=False
        self.app.protocol=None;self.app.dispatcher.protocol=None
        self.assertEqual(self.command('QR_WRITE'),'ERR:NF55G_NOT_CONNECTED')
        self.assertEqual(self.app.qr_write.state,'READY')
        self.assertEqual(self.frames(),[])

    def test_ambiguous_write_consumes_no_id_result_and_invalidates(self):
        self.setup_app([ScenarioStep.ack_timeout(),ScenarioStep.ack_timeout()])
        self.acquire();self.command('QR_DATA?')
        self.app.cache.validate('INFO',{},'TEST')
        self.assertEqual(self.command('QR_WRITE'),'ERR:QR_WRITE:ACK_TIMEOUT:AMBIGUOUS=1')
        count=len(self.frames())
        self.assertEqual(self.command('QR_WRITE'),'ERR:QR_CONSUMED')
        self.assertEqual(len(self.frames()),count)
        self.assertFalse(self.app.cache.is_valid('INFO'))

    def test_host_arm_waits_and_does_not_accept_old_host_acquisition(self):
        self.setup_app(arm=True)
        response=self.command('QR_SCAN 10000')
        token=response.split(':')[-1];host=(token[1:17].upper()+token[-8:]).encode()
        self.assertEqual(self.command('QR_GET?'),'ERR:QR_ARMING')
        self.qr.rx.extend(record(1,b'0'*24+b'\0',16))
        self.qr.rx.extend(record(2,b'0'*24+QR.encode(),17));self.app.service_once()
        self.assertEqual(self.command('QR_GET?'),'ERR:QR_ARMING')
        self.qr.rx.extend(record(3,host+b'\0',16));self.app.service_once()
        self.assertEqual(self.command('QR_GET?'),'ERR:QR_READING')
        self.qr.rx.extend(record(4,host+QR.encode(),17));self.app.service_once()
        self.assertEqual(self.command('QR_GET?'),'OK:QR_GET:'+QR)
        self.assertEqual(self.frames(),[])

    def test_explicit_id_format_remains_compatible(self):
        self.setup_app([ScenarioStep.ack_response('SS')]);token=self.acquire()
        self.assertEqual(self.command('QR_GET? '+token),'OK:QR_GET:'+token+':'+QR)
        self.assertEqual(self.command('QR_DATA? '+token),'OK:QR_DATA:'+token+':'+serial_data_from_qr(QR).hex())
        self.assertEqual(self.command('QR_WRITE '+token),'OK:QR_WRITE:'+token)

    def test_first_complete_result_not_overwritten_by_unsolicited_next_qr(self):
        self.setup_app();self.acquire()
        self.qr.rx.extend(record(2,OTHER));self.app.service_once()
        self.assertEqual(self.command('QR_GET?'),'OK:QR_GET:'+QR)


if __name__=='__main__':unittest.main()
