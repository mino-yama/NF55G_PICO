"""ユーザー側ターミナル用。正常1セット＋残49セットを一度だけ実行する。"""
import json,msvcrt,os
from pathlib import Path
import run_integration_sequence_v3 as v3

ROOT=Path(__file__).resolve().parents[1]
job=ROOT/'docs/Integration_Sequence/V3/terminal_target50_20261129'
prior=ROOT/'docs/Integration_Sequence/V3/runs/run_20261129_114028_768361'

def main():
    previous=json.loads((prior/'result.json').read_text(encoding='utf-8'))
    assert previous['completed_sets']==1 and previous['status']=='STOPPED'
    job.mkdir(parents=True,exist_ok=True)
    with (job/'terminal.lock').open('a+b') as lock:
        lock.seek(0)
        if os.fstat(lock.fileno()).st_size==0:lock.write(b'0');lock.flush()
        lock.seek(0)
        try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            print('Already running in another terminal. No device access.',flush=True)
            return 2
        # 同じジョブの二重実行・終了後の誤再実行を防ぐ。
        if (job/'terminal_start.json').exists():
            print('This job has already been started. Review its logs before another launch.',flush=True)
            return 2
        plan=dict(target_total=50,previous_completed=1,additional_planned=49,
                  previous_run=str(prior),command_interval_seconds=.1,inter_set_seconds=60,
                  execution='USER_VISIBLE_TERMINAL',status='RUNNING')
        (job/'terminal_start.json').open('x',encoding='utf-8').write(json.dumps(plan,ensure_ascii=False,indent=2))
        code=v3.main(['--execute','--count','49','--command-interval-seconds','0.1',
                      '--interval-seconds','60','--output-root',str(job/'runs')])
        runs=sorted((job/'runs').glob('run_*'))
        if runs:
            result=json.loads((runs[-1]/'result.json').read_text(encoding='utf-8'))
            plan.update(additional_completed=result['completed_sets'],total_completed=1+result['completed_sets'],
                        latest_run=str(runs[-1]),test_status=result['status'],
                        timeout_count=result.get('timeout_count',0))
        plan.update(status='PROCESS_EXITED',exit_code=code)
        v3.persist_json(job/'terminal_result.json',plan)
        print('Cumulative completed: {}/50'.format(plan.get('total_completed',1)),flush=True)
        return code

if __name__=='__main__':raise SystemExit(main())
