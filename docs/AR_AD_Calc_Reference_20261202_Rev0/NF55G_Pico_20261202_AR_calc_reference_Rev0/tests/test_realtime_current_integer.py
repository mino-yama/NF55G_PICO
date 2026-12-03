"""r1 p.38 13.4.1の電流3欄をmA整数のままATEへ返す。"""
import unittest
from src.nf55_decode import decode_realtime
from src.main import FixtureApp
from src.mock_nf55g import MockUART,MockNF55GScenario,ScenarioStep
from tests.test_decoder_complete import d0_payload
from tests.test_runtime_integration import BytePort


class RealtimeCurrentIntegerTests(unittest.TestCase):
    def test_unsigned_16_bit_ma_values_are_not_divided_by_1000(self):
        for value in (0,1,500,1850,65535):
            raw='{:04X}'.format(value)
            data='2EE0'+raw+'1770'+'1800'+raw+raw+'0'*26
            decoded=decode_realtime(data)
            for name in ('IOUT12','CHG_CURR','BATT_CURR'):
                self.assertIs(type(decoded[name]),int)
                self.assertEqual(decoded[name],value)
            self.assertEqual(decoded['VOUT12'],12.0)
            self.assertEqual(decoded['BATT_VOLT'],6.0)

    def test_fragmented_ate_queries_return_bare_ma_integers_without_refresh(self):
        payload=d0_payload()
        for start,value in ((16,1850),(28,500),(32,65535)):
            payload=payload[:start]+'{:04X}'.format(value)+payload[start+4:]
        uart=MockUART(scenario=MockNF55GScenario([ScenarioStep.ack_response('D0',payload)]))
        ate=BytePort(b'DATA_REFRESH\rIOUT12?\rCHG_CURR?\rBATT_CURR?\r',max_write=2)
        app=FixtureApp(nf55_uart=uart,ate_uart=ate)
        for _ in range(100):app.service_once()
        self.assertEqual(bytes(ate.tx),b'OK\r1850\r500\r65535\r')
        self.assertEqual(len([frame for frame in uart.tx_log if frame.startswith(b'\x02')]),1)
