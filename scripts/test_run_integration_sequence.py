"""固定シーケンスの必須読出しと回数指定を確認する。"""
from contextlib import redirect_stdout,redirect_stderr
import datetime as dt
import io
import json
import unittest
from unittest.mock import patch

import run_integration_sequence as sequence
from test_run_integration_expanded_20261128 import Device


class SequenceTest(unittest.TestCase):
    def simulate(self,count=1,link=None):
        link = link or Device()
        waits = []
        runner = sequence.SequenceRunner(link,io.StringIO(),'CLEAR_ALL',count=count,
            sleep=waits.append,now=lambda:dt.datetime(2026,11,28,12,tzinfo=sequence.base.JST))
        with redirect_stdout(io.StringIO()):
            result=runner.run()
        return result,link.commands,waits

    def test_repeat_three_and_d0_d5_after_every_observation(self):
        result,commands,waits=self.simulate(3)
        self.assertEqual(result['status'],'SEQUENCE_COMPLETE',result)
        self.assertEqual(result['sequence_id'],sequence.SEQUENCE_ID)
        self.assertEqual(result['completed_sets'],3)
        self.assertEqual(waits.count(60),2)
        self.assertEqual(len(result['per_set']),3)
        for row in result['per_set']:
            self.assertTrue(row['completed'])
            self.assertGreaterEqual(row['info_refresh'],row['data_refresh'])
            self.assertEqual(row['data_queries'],43*row['data_refresh'])
            self.assertEqual(row['info_queries'],26*row['info_refresh'])
        # D0の次の観測点までに、D1とD5を必ず読む。
        indices=[i for i,c in enumerate(commands) if c=='DATA_REFRESH']
        for start,end in zip(indices,indices[1:]+[len(commands)]):
            self.assertIn('STATUS_REFRESH',commands[start:end])
            self.assertIn('INFO_REFRESH',commands[start:end])

    def test_d5_timeout_never_completes_set(self):
        result,commands,_=self.simulate(link=Device(fail='INFO_REFRESH'))
        self.assertEqual(result['status'],'STOPPED')
        self.assertEqual(result['completed_sets'],0)
        self.assertFalse(result['per_set'][0]['completed'])
        self.assertNotIn('CLEAR_ALL',commands)

    def test_preview_does_not_open_serial(self):
        output=io.StringIO()
        with patch.dict('sys.modules',{'serial':None}),redirect_stdout(output):
            self.assertEqual(sequence.main(['--count','8']),0)
        plan=json.loads(output.getvalue())
        self.assertEqual(plan['count'],8)
        self.assertFalse(plan['hardware_sent'])

    def test_count_required_for_execute_and_invalid_counts_rejected(self):
        for args in (['--execute'],['--count','0'],['--count','-1'],['--interval-seconds','nan']):
            with self.subTest(args=args),redirect_stderr(io.StringIO()),self.assertRaises(SystemExit) as raised:
                sequence.main(args)
            self.assertEqual(raised.exception.code,2)

    def test_entrypoint_passes_count_and_restores_factory(self):
        previous=sequence.base.Runner
        captured={}
        def dispatch(args):
            captured['args']=args
            captured['runner']=sequence.base.Runner
            return 0
        with patch.object(sequence.base,'main',side_effect=dispatch):
            self.assertEqual(sequence.main(['--execute','--count','7']),0)
        self.assertIs(captured['runner'],sequence.SequenceRunner)
        self.assertIs(sequence.base.Runner,previous)
        args=captured['args']
        self.assertEqual(args[args.index('--count')+1],'7')
        self.assertEqual(args[args.index('--interval-seconds')+1],'60')
        self.assertEqual(args[args.index('--clear-command')+1],'CLEAR_ALL')


if __name__=='__main__':
    unittest.main()
