"""CAL_WRITE応答を未受信のままARへ進んだときのFIFO受信ずれを再現する。"""
import struct
import unittest
from src.main import FixtureApp
from src.mock_nf55g import FakeClock,MockUART,MockNF55GScenario,ScenarioStep
from tests.test_runtime_integration import BytePort


class AteUnreadWriteReplyTests(unittest.TestCase):
    def fixture(self):
        clock=FakeClock()
        nf=MockUART(clock=clock,scenario=MockNF55GScenario([
            ScenarioStep.ack_response('AD',b'420003D14449ECAA'),
            ScenarioStep.ack_response('AR',b'0003D100000000'*10)]))
        ate=BytePort(max_write=2)
        app=FixtureApp(ate_uart=ate,nf55_uart=nf,clock=clock,calibration_sample_enabled=True)
        self.assertEqual(app.execute_ate_line('TEST_START'),'OK')
        app.cache.validate('INFO',{'FW_REV':'S1.14B','UNIT_SERIAL':'000001'},'D5')
        token=app.measurements.begin('BATT_CHG','B')
        app.measurements.complete(token,b'raw','0.8069','mV')
        self.assertEqual(app.execute_ate_line('CAL_MEASUREMENT_BATT_CHG? B'),'0.8069')
        return app,ate

    def send(self,app,ate,text):
        ate.rx.extend(text.encode()+b'\r')
        for _ in range(100):app.service_once()

    def test_read_after_ar_gets_unread_previous_cal_write_reply_first(self):
        app,ate=self.fixture()
        self.send(app,ate,'CAL_WRITE_BATT_CHG B')
        # ATEが読み取らないので送出済みデータを受信待ちバッファへ残したものとして扱う。
        write_reply=bytes(ate.tx)
        self.assertTrue(write_reply.startswith(('OK:CAL_WRITE:' + struct.pack('>f', 806.9).hex().upper() + ':977:').encode()))
        self.send(app,ate,'AR_READ_BATT_CHG B')
        replies=bytes(ate.tx).split(b'\r')
        self.assertEqual(replies[0]+b'\r',write_reply)
        self.assertEqual(replies[1],b'0')
        self.assertEqual(replies[2],b'')

    def test_consuming_write_reply_before_ar_keeps_command_response_pairing(self):
        app,ate=self.fixture()
        self.send(app,ate,'CAL_WRITE_BATT_CHG B')
        self.assertTrue(bytes(ate.tx).startswith(('OK:CAL_WRITE:' + struct.pack('>f', 806.9).hex().upper() + ':977:').encode()))
        ate.tx.clear()  # ATEがCAL_WRITE応答を1行受信済み。
        self.send(app,ate,'AR_READ_BATT_CHG B')
        self.assertEqual(bytes(ate.tx),b'0\r')
