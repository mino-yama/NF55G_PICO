"""送信間隔と、実QR処理を通る疑似入力／SS読戻し・復元をMockで確認する。"""
from contextlib import redirect_stdout
import datetime as dt
import io
import unittest

import integration_qr_sim_ram as ram
import run_integration_sequence_v2 as v2
from test_run_integration_expanded_20261128 import Device


class PaceTest(unittest.TestCase):
    def test_all_command_starts_at_least_100ms_apart_and_long_response_not_delayed(self):
        clock=[0.0]
        waits=[]
        sent=[]
        class Inner:
            synchronized=True
            def idle_check(self):pass
            def exchange(self,command,event):
                sent.append(clock[0])
                clock[0] += .3 if command=='LONG' else .02
                return 'OK'
        def sleep(seconds):waits.append(seconds);clock[0]+=seconds
        link=v2.PacedLink(Inner(),.1,clock=lambda:clock[0],sleep=sleep)
        for command in ('A','B','LONG','C'):
            link.exchange(command,{})
        self.assertEqual(len(sent),4)
        self.assertTrue(all(b-a >= .1-1e-9 for a,b in zip(sent,sent[1:])))
        self.assertAlmostEqual(sent[3]-sent[2],.3)


class QRDevice(Device):
    def __init__(self):
        super().__init__()
        self.original=dict(self.info)
    def exchange(self,command,event):
        if command.startswith('IT_QR_BASELINE '):
            reply='OK:IT_QR_BASELINE:'+(b'S1.14B00010001000001'+b'0'*80).hex()
        elif command.startswith('QR_SCAN '):reply='OK:QR_PENDING:Q0123456789abcdef-00000001-00000001'
        elif command.startswith('QR_GET? '):reply='OK:QR_GET:'+command.split()[1]+':'+ram.LABEL
        elif command.startswith('QR_DATA? '):reply='OK:QR_DATA:'+command.split()[1]+':'+ram.TARGET.hex()
        elif command.startswith('QR_WRITE '):
            self.info.update(UNIT_REV='A03 ',UNIT_LOT='2601',UNIT_SERIAL='000002')
            reply='OK:QR_WRITE:'+command.split()[1]
        elif command.startswith('IT_QR_RESTORE '):self.info=dict(self.original);reply='OK'
        elif command.startswith('IT_QR_VERIFY ') or command=='QR_CANCEL':reply='OK'
        else:return super().exchange(command,event)
        self.commands.append(command)
        return reply


class RunnerTest(unittest.TestCase):
    def test_twenty_sets_qr_write_restore_and_ten_second_set_wait(self):
        device=QRDevice()
        waits=[]
        runner=v2.SequenceV2(device,io.StringIO(),'CLEAR_ALL',count=20,interval=10,
            sleep=waits.append,now=lambda:dt.datetime(2026,11,28,12,tzinfo=v2.base.JST),run_token='abcdef')
        with redirect_stdout(io.StringIO()):result=runner.run()
        self.assertEqual(result['status'],'SEQUENCE_COMPLETE',result)
        self.assertEqual(result['completed_sets'],20)
        self.assertEqual(waits.count(10),19)
        self.assertEqual(len(result['qr_trials']),20)
        self.assertTrue(all(r['restore_verified'] for r in result['qr_trials']))
        self.assertEqual(device.info,device.original)
        self.assertEqual(sum(c.startswith('QR_WRITE ') for c in device.commands),20)


class RamHookTest(unittest.TestCase):
    def setup_app(self,wrong_non_target=False):
        from src.main import FixtureApp
        from src.mock_nf55g import FakeClock,MockUART,MockNF55GScenario,ScenarioStep
        from tests.test_qr_ss_workflow import QRPort
        clock=FakeClock()
        before=b'S1.14B00010001000001'+b'0'*80
        after=before[:6]+ram.TARGET[6:20]+before[20:]
        if wrong_non_target:after=after[:20]+b'1'+after[21:]
        steps=[ScenarioStep.ack_response('D5',before),ScenarioStep.ack_response('SS'),
               ScenarioStep.ack_response('D5',after),ScenarioStep.ack_response('SS'),
               ScenarioStep.ack_response('D5',before)]
        uart=MockUART(clock,MockNF55GScenario(steps))
        old=QRPort()
        app=FixtureApp(nf55_uart=uart,clock=clock,qr_transport=old,qr_host_arm=True)
        context=ram.install(app,'abcdef')
        self.assertEqual(app.execute_ate_line('TEST_START'),'OK')
        self.assertEqual(app.execute_ate_line('INFO_REFRESH'),'OK')
        return app,uart,context,before,old

    def acquire_and_write(self,app):
        self.assertTrue(app.execute_ate_line('IT_QR_BASELINE abcdef').startswith('OK:IT_QR_BASELINE:'))
        pending=app.execute_ate_line('QR_SCAN 60000')
        token=pending.split(':')[-1]
        app.service_once()
        self.assertEqual(app.execute_ate_line('QR_GET? '+token),'OK:QR_GET:'+token+':'+ram.LABEL)
        self.assertEqual(app.execute_ate_line('QR_DATA? '+token),'OK:QR_DATA:'+token+':'+ram.TARGET.hex())
        self.assertEqual(app.execute_ate_line('QR_WRITE '+token),'OK:QR_WRITE:'+token)

    def test_normal_route_writes_only_target_unit_and_restores_exact_original(self):
        from src.frame import parse_frame
        app,uart,context,before,old=self.setup_app()
        self.acquire_and_write(app)
        self.assertEqual(app.execute_ate_line('INFO_REFRESH'),'OK')
        self.assertEqual(app.execute_ate_line('UNIT_SERIAL?'),'000002')
        self.assertEqual(app.execute_ate_line('IT_QR_RESTORE abcdef'),'OK')
        self.assertEqual(app.execute_ate_line('INFO_REFRESH'),'OK')
        self.assertEqual(app.protocol.last_result.response_data,before)
        self.assertEqual(app.execute_ate_line('IT_QR_VERIFY abcdef'),'OK')
        self.assertEqual(app.execute_ate_line('IT_QR_RESTORE abcdef'),'ERR:IT_QR_RESTORE_CONSUMED')
        frames=[parse_frame(x) for x in uart.tx_log if x.startswith(b'\2')]
        self.assertEqual([f.cmd for f in frames],['D5','SS','D5','SS','D5'])
        self.assertEqual(frames[1].data,ram.TARGET)
        self.assertEqual(frames[3].data,b'F'*6+before[6:20]+b'F'*30)
        self.assertEqual(app.execute_ate_line('TEST_END'),'OK')
        context.detach()
        self.assertIs(app.qr_write.transport,old)
        self.assertTrue(context.detached)

    def test_non_target_mismatch_blocks_restore_without_product_send(self):
        app,uart,context,_,_=self.setup_app(wrong_non_target=True)
        self.acquire_and_write(app)
        self.assertEqual(app.execute_ate_line('INFO_REFRESH'),'OK')
        count=len(uart.tx_log)
        self.assertEqual(app.execute_ate_line('IT_QR_RESTORE abcdef'),'ERR:IT_QR_NON_TARGET_MISMATCH')
        self.assertEqual(len(uart.tx_log),count)
        self.assertFalse(context.restore_verified)

    def test_wrong_token_no_trial_and_unguarded_write_never_send(self):
        app,uart,_,_,_=self.setup_app()
        count=len(uart.tx_log)
        self.assertEqual(app.execute_ate_line('IT_QR_BASELINE bad'),'ERR:IT_QR_TOKEN')
        self.assertEqual(app.execute_ate_line('QR_WRITE Q0'),'ERR:IT_QR_WRITE_GUARD')
        self.assertEqual(len(uart.tx_log),count)


if __name__=='__main__':unittest.main()
