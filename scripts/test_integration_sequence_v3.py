"""継続・二度目無応答・境界回復・二重SS防止と50セットを実機なしで検証する。"""
from contextlib import redirect_stdout
import datetime as dt
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import run_integration_sequence_v3 as v3
import integration_retry_ram_v3 as ram3
import test_integration_sequence_v2 as oldtests


class Device(oldtests.QRDevice):
    def __init__(self, faults=None):
        super().__init__()
        self.info.update(FW_REV='S1.14B', UNIT_REV='0001', UNIT_LOT='0001', UNIT_SERIAL='000001')
        self.original = dict(self.info)
        self.faults = {k:list(v) for k,v in (faults or {}).items()}
        self.recoveries = 0
    def recover_boundary(self, event):
        self.recoveries += 1
        event['late_rx_hex'] = '4f4b0d'
        self.synchronized = True
    def mark_unsynchronized(self):self.synchronized=False
    def exchange(self, command, event):
        queue = self.faults.get(command)
        if queue:
            failure=queue.pop(0)
            if failure=='PC_TIMEOUT':
                self.commands.append(command)
                self.synchronized=False
                raise TimeoutError('PC timeout')
            if failure is not None:
                self.commands.append(command)
                return failure
        if command.startswith('IT_RETRY_ARM '):
            self.commands.append(command)
            return 'OK:IT_RETRY_ARM:REEXECUTE'
        if command.startswith('IT_QR_WRITTEN_VERIFY '):
            self.commands.append(command)
            return 'OK'
        return super().exchange(command,event)


class RunnerTests(unittest.TestCase):
    def runner(self, device=None, count=1, **kwargs):
        device=device or Device()
        output=io.StringIO();timeouts=io.StringIO();waits=[]
        runner=v3.SequenceV3(device,output,'CLEAR_ALL',run_token='abcdef',count=count,interval=60,
            sleep=waits.append,now=lambda:dt.datetime(2026,11,29,12,tzinfo=v3.base.JST),
            timeout_output=timeouts,**kwargs)
        return runner,device,output,timeouts,waits
    def execute(self, **kwargs):
        runner,device,output,timeouts,waits=self.runner(**kwargs)
        with redirect_stdout(io.StringIO()):result=runner.run()
        return result,device,output,timeouts,waits
    def test_fifty_sets_and_reduced_info_query_coverage(self):
        r,d,_,_,waits=self.execute(count=50)
        self.assertEqual(r['status'],'SEQUENCE_COMPLETE',r)
        self.assertEqual(r['completed_sets'],50)
        self.assertEqual(waits.count(60),49)
        self.assertEqual(r['timeout_count'],0)
        self.assertEqual(d.info,d.original)
        self.assertTrue(all(x['restore_verified'] for x in r['qr_trials']))
        for row in r['per_set']:
            self.assertEqual(row['info_queries'],46)
            self.assertEqual(row['info_refresh'],17)
            self.assertEqual(row['data_refresh'],28)
            self.assertEqual(row['status_refresh'],28)
        self.assertFalse(any(c in d.commands for c in ['ADU_REV?','BBU_SERIAL?','FAN_WNG_THD?']))
        self.assertEqual(d.commands.count('CLEAR_ALL'),50)
        self.assertEqual(d.commands.count('QR_WRITE Q0123456789abcdef-00000001-00000001'),50)
    def test_pc_timeout_retries_identical_query_and_finishes(self):
        r,d,out,to,_=self.execute(device=Device({'VOUT12?':['PC_TIMEOUT']}))
        self.assertEqual(r['status'],'SEQUENCE_COMPLETE',r)
        self.assertEqual(r['timeout_count'],1)
        self.assertEqual(r['timeouts_by_command'],{'VOUT12?':1})
        self.assertEqual(r['recovered_commands'],1)
        self.assertEqual(r['timeout_events'][0]['outcome'],'RECOVERED')
        events=[json.loads(x) for x in out.getvalue().splitlines()]
        query=[x for x in events if x['command']=='VOUT12?' and x.get('role')=='COMMAND']
        self.assertEqual([x['attempt'] for x in query[:2]],[1,2])
        self.assertIn('late_rx_hex',next(x for x in events if x['role']=='RECOVERY_BOUNDARY'))
        self.assertIn('"event": "TIMEOUT"',to.getvalue())
    def test_product_ack_timeout_is_counted_and_same_control_retried(self):
        command='ERP_SET_0_0'
        r,d,_,_,_=self.execute(device=Device({command:['ERR:ACK_TIMEOUT']}))
        self.assertEqual(r['status'],'SEQUENCE_COMPLETE',r)
        self.assertEqual(r['timeouts_by_command'],{command:1})
        self.assertEqual(d.commands.count(command),2)
        self.assertEqual(r['retry_count'],1)
    def test_second_timeout_stops_without_further_control_or_end(self):
        r,d,_,_,_=self.execute(device=Device({'VOUT12?':['PC_TIMEOUT','PC_TIMEOUT']}))
        self.assertEqual(r['status'],'STOPPED')
        self.assertEqual(r['completed_sets'],0)
        self.assertEqual(r['timeout_count'],2)
        self.assertTrue(all(t['outcome']=='STOPPED' for t in r['timeout_events']))
        self.assertEqual(d.commands[-1],'VOUT12?')
        self.assertNotIn('D2_REFRESH',d.commands)
        self.assertNotIn('TEST_END',d.commands)
        self.assertTrue(r['test_may_be_active'])
    def test_retry_rejection_stops_and_preserves_timeout(self):
        r,d,_,_,_=self.execute(device=Device({'VOUT12?':['PC_TIMEOUT','ERR:BUSY']}))
        self.assertEqual(r['timeout_count'],1)
        self.assertEqual(r['timeout_events'][0]['outcome'],'STOPPED')
        self.assertEqual(d.commands[-1],'VOUT12?')
    def test_failed_recovery_probe_timeout_is_also_counted_and_no_resend(self):
        runner,d,_,_,_=self.runner(Device({'VOUT12?':['PC_TIMEOUT'],'*IDN?':['PC_TIMEOUT']}))
        with redirect_stdout(io.StringIO()),self.assertRaises(TimeoutError):runner.ask('VOUT12?')
        self.assertEqual(runner.result['timeout_count'],2)
        self.assertEqual(runner.result['timeouts_by_command'],{'VOUT12?':1,'*IDN?':1})
        self.assertTrue(all(x['outcome']=='STOPPED' for x in runner.result['timeout_events']))
        self.assertEqual(d.commands.count('VOUT12?'),1)
    def test_busy_or_stale_recovery_reply_stops_before_repeat(self):
        for command,reply in [('*IDN?','OK'),('COMM_STATUS?','OK:state=WAIT_ACK')]:
            runner,d,_,_,_=self.runner(Device({'VOUT12?':['PC_TIMEOUT'],command:[reply]}))
            with redirect_stdout(io.StringIO()),self.assertRaises(v3.base.TrialError):runner.ask('VOUT12?')
            self.assertEqual(d.commands.count('VOUT12?'),1)
    def test_non_timeout_error_never_retried(self):
        r,d,_,_,_=self.execute(device=Device({'VOUT12?':['ERR:FRAME']}))
        self.assertEqual(r['timeout_count'],0)
        self.assertEqual(d.commands.count('VOUT12?'),1)
        self.assertEqual(r['status'],'STOPPED')
    def test_final_info_mismatch_is_not_a_successful_set(self):
        d=Device();exchange=d.exchange
        def change(command,event):
            reply=exchange(command,event)
            if command=='CLEAR_LOG':d.info['UNIT_LOT']='DIFF'
            return reply
        d.exchange=change
        r,_,_,_,_=self.execute(device=d)
        self.assertEqual(r['completed_sets'],0)
        self.assertIn('Final selected INFO differs',r['error'])
    def test_progress_written_before_send_and_timeout_summary_persisted(self):
        saved=[];progress=[]
        runner,d,_,_,_=self.runner(Device({'X?':['PC_TIMEOUT']}),
            checkpoint=lambda value:saved.append(json.loads(json.dumps(value))),
            progress_checkpoint=lambda value:progress.append(dict(value)))
        exchange=d.exchange
        def observe(command,event):
            self.assertEqual(progress[-1]['phase'],'SENDING')
            self.assertEqual(progress[-1]['command'],command)
            return exchange(command,event)
        d.exchange=observe
        with redirect_stdout(io.StringIO()):runner.ask('X?')
        self.assertTrue(any(x['timeout_count']==1 for x in saved))
        self.assertEqual(progress[-1]['phase'],'ATTEMPT_FINISHED')


class BoundaryTests(unittest.TestCase):
    def test_pacing_clock_crossing_deadline_never_requests_negative_sleep(self):
        readings=iter([.099,.101,.101]);sleeps=[]
        class Inner:
            def idle_check(self):pass
            def exchange(self,command,event):return 'OK'
        def sleep(seconds):
            self.assertGreaterEqual(seconds,0)
            sleeps.append(seconds)
        link=v3.RecoveryLink(Inner(),None,clock=lambda:next(readings),sleep=sleep)
        link.last_sent=0
        event={}
        self.assertEqual(link.exchange('X',event),'OK')
        self.assertAlmostEqual(sleeps[0],.001)
        self.assertGreaterEqual(event['send_gap_ms'],100)

    def test_v3_pacing_allows_long_response_and_paces_recovery_commands(self):
        clock=[0.0];sent=[]
        class Inner:
            def idle_check(self):pass
            def exchange(self,command,event):
                sent.append(clock[0]);clock[0]+=.3 if command=='LONG' else .02
                return 'OK'
        link=v3.RecoveryLink(Inner(),None,clock=lambda:clock[0],sleep=lambda s:clock.__setitem__(0,clock[0]+s))
        for command in ('QUERY?','*IDN?','LONG','RETRY'):
            link.exchange(command,{})
        self.assertTrue(all(b-a>=.1-1e-9 for a,b in zip(sent,sent[1:])))
        self.assertAlmostEqual(sent[3]-sent[2],.3)
    def test_late_partial_response_preserved_and_continuous_stream_fails_bounded(self):
        for continuous in (False,True):
            clock=[0.0]
            class Inner:
                synchronized=False
            class Port:
                in_waiting=0
                def read(self,count):
                    clock[0]+=.05
                    return b'O' if continuous or clock[0]<.12 else b''
            inner=Inner();event={}
            link=v3.RecoveryLink(inner,Port(),clock=lambda:clock[0],sleep=lambda seconds:None)
            if continuous:
                with self.assertRaises(v3.base.TrialError):link.recover_boundary(event)
                self.assertLessEqual(clock[0],2.1)
                self.assertFalse(inner.synchronized)
            else:
                link.recover_boundary(event)
                self.assertEqual(event['late_rx_hex'],'4f4f')
                self.assertTrue(inner.synchronized)
    def test_atomic_checkpoint_is_valid_json(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'result.json'
            v3.persist_json(path,{'completed_sets':0})
            v3.persist_json(path,{'completed_sets':1})
            self.assertEqual(json.loads(path.read_text())['completed_sets'],1)

    def test_transient_replace_lock_retries_without_losing_progress(self):
        clock=[0.0];attempts=[]
        original=Path.replace
        def replace(path,target):
            attempts.append(1)
            if len(attempts)<3:raise PermissionError(13,'simulated sharing lock')
            return original(path,target)
        with tempfile.TemporaryDirectory() as folder,patch.object(Path,'replace',replace):
            path=Path(folder)/'progress.json'
            v3.persist_json(path,{'command':'CHARGE_END?'},clock=lambda:clock[0],sleep=lambda s:clock.__setitem__(0,clock[0]+s))
            self.assertEqual(json.loads(path.read_text())['command'],'CHARGE_END?')
            self.assertEqual(len(attempts),3)

    def test_persistent_file_lock_stops_bounded_and_keeps_temporary_evidence(self):
        clock=[0.0]
        with tempfile.TemporaryDirectory() as folder,patch.object(Path,'replace',side_effect=PermissionError(13,'locked')):
            path=Path(folder)/'progress.json'
            with self.assertRaises(PermissionError):
                v3.persist_json(path,{'command':'CHARGE_END?'},clock=lambda:clock[0],
                    sleep=lambda s:clock.__setitem__(0,clock[0]+s),lock_timeout=.1)
            self.assertLess(clock[0],.13)
            self.assertEqual(json.loads(path.with_suffix('.json.tmp').read_text())['command'],'CHARGE_END?')


class RamRetryTests(unittest.TestCase):
    def arm(self,app,command):
        self.assertEqual(app.execute_ate_line('*IDN?'),'NF55G_PICO_FIXTURE,Rev.0')
        self.assertEqual(app.execute_ate_line('COMM_STATUS?'),'OK:state=IDLE')
        return app.execute_ate_line('IT_RETRY_ARM abcdef '+command.encode().hex())
    def test_test_start_retry_does_not_create_another_trial(self):
        from src.main import FixtureApp
        from src.mock_nf55g import FakeClock,MockUART,MockNF55GScenario
        clock=FakeClock()
        app=FixtureApp(nf55_uart=MockUART(clock,MockNF55GScenario([])),clock=clock)
        context=ram3.install(app,'abcdef')
        self.assertEqual(app.execute_ate_line('TEST_START'),'OK')
        trial=app.logger.trial_id
        self.assertEqual(self.arm(app,'TEST_START'),'OK:IT_RETRY_ARM:REDELIVER_ACCEPTED')
        self.assertEqual(app.execute_ate_line('TEST_START'),'OK')
        self.assertEqual(app.logger.trial_id,trial)
        app.execute_ate_line('TEST_END')
        # 次セットのSTARTはarmなしなので必ず新試行。
        app.execute_ate_line('TEST_START')
        self.assertNotEqual(app.logger.trial_id,trial)
    def test_qr_write_and_restore_retry_do_not_send_duplicate_ss(self):
        # 既存Mockシナリオを使い、D5/SS/D5/SS/D5の順を維持する。
        helper=oldtests.RamHookTest()
        before=b'S1.14B00010001000001'+b'0'*80
        from src.main import FixtureApp
        from src.mock_nf55g import FakeClock,MockUART,MockNF55GScenario,ScenarioStep
        clock=FakeClock();after=before[:6]+v3.qr.TARGET[6:20]+before[20:]
        uart=MockUART(clock,MockNF55GScenario([ScenarioStep.ack_response('D5',before),
            ScenarioStep.ack_response('SS'),ScenarioStep.ack_response('D5',after),
            ScenarioStep.ack_response('SS'),ScenarioStep.ack_response('D5',before)]))
        app=FixtureApp(nf55_uart=uart,clock=clock,qr_host_arm=True)
        context=ram3.install(app,'abcdef');app.execute_ate_line('TEST_START');app.execute_ate_line('INFO_REFRESH')
        helper.acquire_and_write(app)
        write='QR_WRITE '+app.qr_write.acquisition_id if hasattr(app.qr_write,'acquisition_id') else context.last_attempt[0]
        count=len(uart.tx_log)
        self.assertEqual(self.arm(app,write),'OK:IT_RETRY_ARM:REDELIVER_ACCEPTED')
        self.assertTrue(app.execute_ate_line(write).startswith('OK:QR_WRITE:'))
        self.assertEqual(len(uart.tx_log),count)
        self.assertEqual(app.execute_ate_line('INFO_REFRESH'),'OK')
        self.assertEqual(app.execute_ate_line('IT_QR_WRITTEN_VERIFY abcdef'),'OK')
        command='IT_QR_RESTORE abcdef'
        self.assertEqual(app.execute_ate_line(command),'OK')
        count=len(uart.tx_log)
        self.assertEqual(self.arm(app,command),'OK:IT_RETRY_ARM:REDELIVER_ACCEPTED')
        self.assertEqual(app.execute_ate_line(command),'OK')
        self.assertEqual(len(uart.tx_log),count)
        self.assertEqual(app.execute_ate_line('INFO_REFRESH'),'OK')
        self.assertEqual(app.execute_ate_line('IT_QR_VERIFY abcdef'),'OK')
        self.assertEqual(context.redeliveries,2)
    def test_retry_arm_requires_exact_previous_command_and_nonce(self):
        from src.main import FixtureApp
        from src.mock_nf55g import FakeClock,MockUART,MockNF55GScenario
        clock=FakeClock()
        app=FixtureApp(nf55_uart=MockUART(clock,MockNF55GScenario([])),clock=clock)
        context=ram3.install(app,'abcdef');app.execute_ate_line('TEST_START')
        self.assertEqual(app.execute_ate_line('IT_RETRY_ARM bad 4142'),'ERR:IT_RETRY_TOKEN')
        self.assertEqual(self.arm(app,'NO_SUCH_COMMAND'),'ERR:IT_RETRY_NOT_LAST_COMMAND')

    def test_ram_bundle_installs_and_probe_retry_does_not_leave_armed_state(self):
        from src.main import FixtureApp
        from src.mock_nf55g import FakeClock,MockUART,MockNF55GScenario
        clock=FakeClock()
        app=FixtureApp(nf55_uart=MockUART(clock,MockNF55GScenario([])),clock=clock)
        namespace={'__name__':'integration_qr_sim_ram_v3_test'}
        exec(v3.ram_source(),namespace)
        context=namespace['install'](app,'abcdef')
        for command in ('*IDN?','COMM_STATUS?'):
            app.execute_ate_line(command)
            self.assertEqual(self.arm(app,command),'OK:IT_RETRY_ARM:REEXECUTE')
            self.assertTrue(app.execute_ate_line(command).startswith(('OK:', 'NF55G')))
            self.assertIsNone(context.armed)
        self.assertEqual(app.execute_ate_line('TEST_START'),'OK')

    def test_actual_protocol_ack_timeout_can_retry_without_reset(self):
        from src.main import FixtureApp
        from src.mock_nf55g import FakeClock,MockUART,MockNF55GScenario,ScenarioStep
        clock=FakeClock();before=b'S1.14B00010001000001'+b'0'*80
        uart=MockUART(clock,MockNF55GScenario([ScenarioStep.ack_timeout(),ScenarioStep.ack_timeout(),
            ScenarioStep.ack_response('D5',before)]))
        app=FixtureApp(nf55_uart=uart,clock=clock);ram3.install(app,'abcdef')
        class Link:
            synchronized=True
            commands=[]
            def idle_check(self):pass
            def recover_boundary(self,event):event['late_rx_hex']=''
            def mark_unsynchronized(self):self.synchronized=False
            def exchange(self,command,event):
                self.commands.append(command)
                return app.execute_ate_line(command)
        link=Link()
        runner=v3.SequenceV3(link,io.StringIO(),'CLEAR_ALL',run_token='abcdef')
        with redirect_stdout(io.StringIO()):self.assertEqual(runner.ask('INFO_REFRESH','OK'),'OK')
        self.assertEqual(runner.result['timeout_count'],1)
        self.assertEqual(runner.result['recovered_commands'],1)
        self.assertTrue(app.cache.is_valid('INFO'))
        self.assertEqual(link.commands.count('INFO_REFRESH'),2)


class TerminalLauncherTests(unittest.TestCase):
    def test_previous_one_plus_new_forty_nine_and_no_second_launch(self):
        import run_integration_terminal_50 as terminal
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);prior=root/'prior';prior.mkdir();job=root/'job'
            (prior/'result.json').write_text(json.dumps({'completed_sets':1,'status':'STOPPED'}))
            calls=[]
            def execute(args):
                calls.append(args)
                out=Path(args[args.index('--output-root')+1])/'run_1';out.mkdir(parents=True)
                (out/'result.json').write_text(json.dumps({'completed_sets':49,'status':'SEQUENCE_COMPLETE'}))
                return 0
            with patch.object(terminal,'prior',prior),patch.object(terminal,'job',job),patch.object(terminal.v3,'main',execute),redirect_stdout(io.StringIO()):
                self.assertEqual(terminal.main(),0)
                self.assertEqual(terminal.main(),2)
            self.assertEqual(len(calls),1)
            self.assertEqual(calls[0][calls[0].index('--count')+1],'49')
            self.assertEqual(json.loads((job/'terminal_result.json').read_text())['total_completed'],50)

    def test_terminal_lock_blocks_duplicate_before_any_device_access(self):
        import run_integration_terminal_50 as terminal
        import msvcrt
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);prior=root/'prior';prior.mkdir();job=root/'job';job.mkdir()
            (prior/'result.json').write_text(json.dumps({'completed_sets':1,'status':'STOPPED'}))
            with (job/'terminal.lock').open('w+b') as lock:
                lock.write(b'0');lock.flush();lock.seek(0)
                msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
                with patch.object(terminal,'prior',prior),patch.object(terminal,'job',job),patch.object(terminal.v3,'main') as execute,redirect_stdout(io.StringIO()):
                    self.assertEqual(terminal.main(),2)
                    execute.assert_not_called()


if __name__=='__main__':unittest.main()
