"""全ATE指令を最短0.1秒間隔で送る統合V2。RAM疑似QR→通常SS→D5照合・復元を含む。"""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import secrets
import sys
import time

import run_integration_sequence as v1
from integration_qr_sim_ram import LABEL,TARGET

base=v1.base
ROOT=Path(__file__).resolve().parents[1]
SEQUENCE_ID='NF55G_INTEGRATION_QR_SIM_WRITE_V2'


class PacedLink:
    def __init__(self,inner,interval=.1,clock=time.monotonic,sleep=time.sleep):
        self.inner,self.interval,self.clock,self.sleep=inner,interval,clock,sleep
        self.last_sent=None
    @property
    def synchronized(self):return self.inner.synchronized
    def idle_check(self):return self.inner.idle_check()
    def exchange(self,command,event):
        if self.last_sent is not None:
            deadline=self.last_sent+self.interval
            while self.clock()<deadline:self.sleep(deadline-self.clock())
        self.inner.idle_check()
        now=self.clock()
        event['send_gap_ms']=None if self.last_sent is None else (now-self.last_sent)*1000
        event['sent_at']=dt.datetime.now(base.JST).isoformat()
        self.last_sent=now
        return self.inner.exchange(command,event)


class SequenceV2(v1.SequenceRunner):
    def __init__(self,*args,run_token,command_interval=.1,**kwargs):
        super().__init__(*args,**kwargs)
        self.run_token=run_token
        self._command_count=0
        self.result.update(sequence_id=SEQUENCE_ID,profile=SEQUENCE_ID,command_interval_seconds=command_interval,
            qr_mode='RAM_SYNTHETIC_HOST_RECORDS_WITH_REAL_QR_WRITE_AND_SS_RESTORE',qr_trials=[],
            excluded=[x for x in self.result['excluded'] if x!='QR/SS'])
        self.result['source_sha256'][Path(__file__).name]=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        harness=Path(__file__).with_name('integration_qr_sim_ram.py')
        self.result['source_sha256'][harness.name]=hashlib.sha256(harness.read_bytes()).hexdigest()

    def ask(self,command,expected=None):
        reply=super().ask(command,expected)
        self._command_count += 1
        if self._command_count % 300 == 0:
            print('PROGRESS set={}/{} total_commands={} last={}'.format(
                self.trial,self.count,self._command_count,command),flush=True)
        return reply

    def meter(self):
        # 直前の共通読出しD5を原本として固定し、SS書込み前にPCへ保存する。
        trial={'set':self.trial,'restore_verified':False,'label':LABEL}
        self.result['qr_trials'].append(trial)
        baseline_reply=self.ask('IT_QR_BASELINE '+self.run_token)
        prefix='OK:IT_QR_BASELINE:'
        if not baseline_reply.startswith(prefix):raise base.TrialError('Missing QR baseline')
        raw=bytes.fromhex(baseline_reply[len(prefix):])
        if len(raw)!=100:raise base.TrialError('Invalid QR baseline length')
        trial['baseline_d5_hex']=raw.hex()
        before=self.info()
        pending=self.ask('QR_SCAN 60000')
        if not pending.startswith('OK:QR_PENDING:'):raise base.TrialError('Expected simulated QR PENDING')
        token=pending.split(':')[-1]
        trial['acquisition_id']=token
        self.ask('QR_GET? '+token,'OK:QR_GET:'+token+':'+LABEL)
        self.ask('QR_DATA? '+token,'OK:QR_DATA:'+token+':'+TARGET.hex())
        self.ask('QR_WRITE '+token,'OK:QR_WRITE:'+token)
        retry=self.ask('RETRY_COUNT?')
        if not re.fullmatch(r'OK:cmd=\d+,rsp=\d+',retry):raise base.TrialError('Invalid QR retry count')
        trial['write_completed']=True
        after=self.info()
        expected=dict(before,UNIT_REV='A03 ',UNIT_LOT='2601',UNIT_SERIAL='000002')
        if after!=expected:raise base.TrialError('QR write/non-target D5 mismatch')
        trial['write_readback_verified']=True
        self.refresh('IT_QR_RESTORE '+self.run_token)
        if self.info()!=before:raise base.TrialError('QR original INFO not restored')
        self.ask('IT_QR_VERIFY '+self.run_token,'OK')
        trial['restore_verified']=True
        self.ask('QR_CANCEL','OK')
        self.snapshot()
        super().meter()


def manage_ram(port,source,token,action,record_path):
    from mpremote.transport_serial import SerialTransport
    remote=None
    entered=False
    result={'action':action}
    try:
        remote=SerialTransport(port,timeout=2)
        remote.enter_raw_repl(soft_reset=False)
        entered=True
        header="import sys,json,binascii,machine\na=sys.modules['src.main'].active_app\nassert binascii.hexlify(machine.unique_id()).decode()=='69f7d45962cfdfad'\nassert not a._comm_busy()\n"
        if action=='install':
            code=header+"assert not a.logger.active and not a.logger.test_running\nns={'__name__':'integration_qr_sim_ram_v2'}\nexec("+repr(source)+",ns)\nc=ns['install'](a,"+repr(token)+")\nprint(json.dumps(c.status()))"
        else:
            code=header+"c=a._integration_qr_v2\nprint(json.dumps(c.status()))\nc.detach()\nprint(json.dumps(c.status()))\na._integration_qr_v2=None"
        stdout,stderr=remote.exec_raw(code,timeout=30)
        result.update(stdout=stdout.decode(),stderr=stderr.decode())
        if stderr:raise RuntimeError(stderr.decode())
        result['status']='OK'
    except Exception as exc:
        result['error']=repr(exc)
        raise
    finally:
        try:
            if remote is not None and entered:
                remote.exec_raw_no_follow("import sys;sys.modules['src.main'].active_app.run()")
                result['app_resume_submitted']=True
        finally:
            if remote is not None:remote.close()
            record_path.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--count',type=int,required=True)
    parser.add_argument('--execute',action='store_true')
    parser.add_argument('--ate-port',default='COM7')
    parser.add_argument('--parent-port',default='COM6')
    parser.add_argument('--interval-seconds',type=float,default=10)
    parser.add_argument('--command-interval-seconds',type=float,default=.1)
    parser.add_argument('--output-root',type=Path,default=ROOT/'docs/Integration_Sequence/V2/runs')
    args=parser.parse_args(argv)
    if args.count<1 or not 0<=args.interval_seconds<float('inf') or not 0<args.command_interval_seconds<float('inf'):parser.error('invalid count/interval')
    if not args.execute:
        print(json.dumps({'sequence_id':SEQUENCE_ID,'count':args.count,'command_interval_seconds':args.command_interval_seconds,
            'inter_set_seconds':args.interval_seconds,'qr_label':LABEL,'qr_write':True,
            'qr_restore':True,'base_sequence':v1.SEQUENCE,'hardware_sent':False},ensure_ascii=False,indent=2))
        return 0
    import serial
    args.output_root.mkdir(parents=True,exist_ok=True)
    out=args.output_root/dt.datetime.now(base.JST).strftime('run_%Y%m%d_%H%M%S_%f')
    out.mkdir()
    token=secrets.token_hex(12)
    result={'status':'STOPPED','planned_sets':args.count,'completed_sets':0,'sequence_id':SEQUENCE_ID}
    installed=False
    print('Records: '+str(out),flush=True)
    try:
        source=Path(__file__).with_name('integration_qr_sim_ram.py').read_text(encoding='utf-8')
        manage_ram(args.parent_port,source,token,'install',out/'ram_install.json')
        installed=True
        with (out/'ate.jsonl').open('x',encoding='utf-8') as log:
            with serial.Serial(args.ate_port,57600,timeout=.05,write_timeout=1) as port:
                assert not port.read(4096),'Preexisting ATE output'
                link=PacedLink(base.AteLink(port),args.command_interval_seconds)
                runner=SequenceV2(link,log,'CLEAR_ALL',count=args.count,interval=args.interval_seconds,run_token=token,command_interval=args.command_interval_seconds)
                result=runner.run()
    except (Exception,KeyboardInterrupt) as exc:
        result['error']=repr(exc)
    finally:
        result.update(ate_port=args.ate_port,parent_port=args.parent_port,ram_token=token,
                      command_interval_seconds=args.command_interval_seconds,inter_set_seconds=args.interval_seconds)
        (out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        if installed:
            try:manage_ram(args.parent_port,'',token,'detach',out/'ram_detach.json')
            except Exception as exc:result['ram_detach_error']=repr(exc)
        (out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(result['status']+': '+str(out),flush=True)
    return 0 if result['status']=='SEQUENCE_COMPLETE' and 'ram_detach_error' not in result else 1


if __name__=='__main__':raise SystemExit(main())
