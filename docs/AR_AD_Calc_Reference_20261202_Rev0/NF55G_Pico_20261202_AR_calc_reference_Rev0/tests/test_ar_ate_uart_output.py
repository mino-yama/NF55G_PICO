"""NF55生フレームからATE UARTまで通し、出力が整形済みREF＋CRだけであることを確認。"""
import unittest
from src.main import FixtureApp
from src.frame import build_frame
from src.mock_nf55g import FakeClock,MockUART,MockNF55GScenario,ScenarioStep
from tests.test_runtime_integration import BytePort


class ARAteUARTOutputTests(unittest.TestCase):
    def fixture(self,step):
        clock=FakeClock()
        scenario=MockNF55GScenario([step])
        nf=MockUART(clock=clock,scenario=scenario)
        ate=BytePort(b'AR_NF_READ_BATT_CHG B\r',max_write=1)
        app=FixtureApp(ate_uart=ate,nf55_uart=nf,clock=clock,calibration_sample_enabled=True)
        self.assertEqual(app.execute_ate_line('TEST_START'),'OK')
        app.cache.validate('INFO',{'FW_REV':'S1.14B','UNIT_SERIAL':'000001'},'D5')
        return app,ate,nf,scenario

    def test_only_formatted_ref_and_cr_are_transmitted_on_ate_uart(self):
        for raw,expected in ((b'00000000',b'0\r'),(b'0000002A',b'42\r'),
                             (b'0000073A',b'1850\r')):
            with self.subTest(raw=raw):
                app,ate,nf,scenario=self.fixture(ScenarioStep.ack_response('AR',(b'0003D1'+raw)*10))
                for _ in range(100):app.service_once()
                self.assertEqual(bytes(ate.tx),expected)
                self.assertNotIn(b'AR',ate.tx)
                self.assertNotIn(b'977',ate.tx)
                self.assertNotIn(b',',ate.tx)
                self.assertEqual(nf.tx_log.count(build_frame('AR')),1)
                self.assertEqual(scenario.handled_command_count,1)

    def test_invalid_ref_sends_error_without_raw_frame_or_numeric_zero(self):
        app,ate,nf,scenario=self.fixture(ScenarioStep.ack_response('AR',b'0003D100000G00'*10))
        for _ in range(100):app.service_once()
        self.assertEqual(bytes(ate.tx),b'ERR:AR_NF_READ_RESPONSE\r')
        self.assertEqual(scenario.handled_command_count,1)
