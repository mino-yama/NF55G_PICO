"""初回起動のHELLO待ちだけを再試行し、機器送信後の安全境界は維持する。"""
import unittest
from src.external_instrument_contract import parse_monitor_request, encode_frame
from src.external_instrument_link import ExternalInstrumentLink
from src.external_instrument_relay import RelayError
from src.mock_nf55g import FakeClock
from tests import test_external_instrument_link as native_test


class StartupRecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        native_test.NativeRelayLinkTests.setUpClass.__func__(cls)

    @classmethod
    def tearDownClass(cls):
        native_test.NativeRelayLinkTests.tearDownClass.__func__(cls)

    def setUp(self):
        self.clock=FakeClock()
        self.transport=native_test.NativeHostTransport(self.lib,self.clock)
        self.link=ExternalInstrumentLink(self.transport,self.clock,b'PARENT01','BFCF2EDB84B0B37F')
        self.kind_log=[]
        original=self.transport.write
        reader=self.transport.frame_reader
        def write(data):
            written=original(data)
            for frame in reader.feed(data[:written]):self.kind_log.append(frame['kind'])
            return written
        self.transport.write=write

    def finish(self,limit=1200,step=None):
        for _ in range(limit):
            if step:step()
            self.link.poll()
            reply=self.link.take_reply()
            if reply is not None:return reply
            self.clock.advance_ms(1)
        self.fail('No reply within bounded fake time')

    def request(self,timeout=500,step=None):
        self.link.start(parse_monitor_request(('EXT_QUERY '+str(timeout)+' *IDN?').encode()))
        return self.finish(step=step)

    def test_first_hello_timeout_does_not_latch_unsent_request(self):
        self.transport.drop_replies=True
        self.assertEqual(self.request(150),'ERR:EXT_TIMEOUT:AMBIGUOUS=0')
        self.assertFalse(self.link.fault)
        self.assertEqual(self.transport.commands,[])
        self.transport.drop_replies=False
        self.assertTrue(self.request().startswith('OK:EXT_RX:32:'))
        self.assertEqual(self.transport.commands,[b'*IDN?\r\n'])

    def test_host_uart_appears_late_in_same_request(self):
        self.transport.drop_replies=True
        reply=self.request(step=lambda:setattr(self.transport,'drop_replies',self.clock.ticks_ms()<220))
        self.assertTrue(reply.startswith('OK:EXT_RX:32:'),reply)
        self.assertGreaterEqual(self.kind_log.count('H'),2)
        self.assertEqual(self.kind_log.count('Q'),1)
        self.assertEqual(self.transport.commands,[b'*IDN?\r\n'])

    def test_usb_not_ready_then_ready_before_deadline(self):
        self.lib.test_ready(self.transport.memory,0)
        reply=self.request(step=lambda:self.lib.test_ready(self.transport.memory,self.clock.ticks_ms()>=220))
        self.assertTrue(reply.startswith('OK:EXT_RX:32:'),reply)
        self.assertEqual(self.transport.commands,[b'*IDN?\r\n'])
        self.assertGreaterEqual(self.clock.ticks_ms(),220)

    def test_usb_never_ready_finishes_without_fault_or_device_send(self):
        self.lib.test_ready(self.transport.memory,0)
        self.assertEqual(self.request(250),'ERR:EXT_LINK_NOT_READY:AMBIGUOUS=0')
        self.assertGreaterEqual(self.clock.ticks_ms(),250)
        self.assertFalse(self.link.fault)
        self.assertEqual(self.transport.commands,[])
        self.lib.test_ready(self.transport.memory,1)
        self.assertTrue(self.request().startswith('OK:EXT_RX:32:'))

    def test_hello_retries_are_rate_limited_and_keep_original_deadline(self):
        self.transport.drop_replies=True
        self.assertEqual(self.request(350),'ERR:EXT_TIMEOUT:AMBIGUOUS=0')
        self.assertEqual(self.clock.ticks_ms(),350)
        self.assertGreaterEqual(self.kind_log.count('H'),2)
        self.assertLessEqual(self.kind_log.count('H'),4)
        self.assertNotIn('Q',self.kind_log)

    def test_partial_hello_timeout_can_recover_without_device_execution(self):
        self.transport.write_limit=1
        self.assertEqual(self.request(10),'ERR:EXT_TIMEOUT:AMBIGUOUS=0')
        self.assertFalse(self.link.fault)
        self.transport.write_limit=64
        self.assertTrue(self.request().startswith('OK:EXT_RX:32:'))
        self.assertEqual(self.transport.commands,[b'*IDN?\r\n'])

    def test_host_fault_remains_latched_and_no_device_request_is_retried(self):
        self.lib.test_fail(self.transport.memory)
        self.assertEqual(self.request(),'ERR:EXT_RECOVERY_REQUIRED:AMBIGUOUS=0')
        self.assertTrue(self.link.fault)
        with self.assertRaisesRegex(RelayError,'RECOVERY_REQUIRED'):self.request()
        self.assertEqual(self.transport.commands,[])

    def test_timeout_after_q_retains_ambiguous_fault_and_never_retries(self):
        self.transport.responses=[]
        self.assertEqual(self.request(150),'ERR:EXT_TIMEOUT:AMBIGUOUS=1')
        self.assertTrue(self.link.fault)
        self.assertEqual(self.kind_log.count('H'),1)
        self.assertEqual(self.kind_log.count('Q'),1)
        self.assertEqual(self.transport.commands,[b'*IDN?\r\n'])
        with self.assertRaisesRegex(RelayError,'RECOVERY_REQUIRED'):self.request()

    def test_wrong_identity_fails_closed_before_q(self):
        self.link.expected_chipid='73AD3A60D10514E9'
        self.assertEqual(self.request(),'ERR:EXT_HOST_IDENTITY:AMBIGUOUS=0')
        self.assertTrue(self.link.fault)
        self.assertNotIn('Q',self.kind_log)

    def test_late_hello_cannot_replace_an_active_device_result(self):
        self.assertTrue(self.request().startswith('OK:EXT_RX:32:'))
        self.transport.responses=[b'F01\r\n']
        self.link.start(parse_monitor_request(b'EXT_QUERY 500 F?'))
        self.transport.rx.extend(encode_frame(b'PARENT01HOSTNONC',0,'h',0,0,b'BFCF2EDB84B0B37F|meter-host-relay-20261123.1|READY'))
        self.assertEqual(self.finish(),'OK:EXT_RX:5:4630310D0A')
        self.assertEqual(self.transport.commands,[b'*IDN?\r\n',b'F?\r\n'])

    def test_management_error_validation_needs_no_str_isalnum(self):
        class MicroString(str):
            def isalnum(self):raise AttributeError('MicroPython has no str.isalnum')
            def split(self,*args,**kwargs):return [MicroString(value) for value in super().split(*args,**kwargs)]
            def replace(self,*args,**kwargs):return MicroString(super().replace(*args,**kwargs))
        class Payload(bytes):
            def decode(self,*args,**kwargs):return MicroString(super().decode(*args,**kwargs))
        self.link.start_management('INFO')
        request=self.link._management
        self.link._receive_management_frame({'request':request['request_id'],'session':self.link.parent_nonce+bytes(8),
            'mode':0,'timeout_ms':1000,'kind':'E','payload':Payload(b'MANAGEMENT_FORMAT|0')})
        self.assertEqual(self.link.take_reply(),'ERR:HOST_MANAGEMENT_FORMAT')
        self.assertFalse(self.link.fault)


if __name__=='__main__':unittest.main()
