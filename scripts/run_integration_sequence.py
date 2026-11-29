"""統合動作テストの固定1セット。実機実行時は--countで繰返し回数を指定する。"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import run_integration_expanded_20261128 as expanded

base = expanded.base
ROOT = Path(__file__).resolve().parents[1]
SEQUENCE_ID = 'NF55G_INTEGRATION_NO_BATTERY_V1'
SEQUENCE = [
    'TEST_START、自己診断・SD状態・ログ破棄数',
    'CLOCK_SYNC（SC、PC日本時刻）、RTC日時・SD使用量',
    '必須共通読出し：D0全43 Query → D1全37 Query → D5全26 Query',
    '元のINFO設定、ERP、充電禁止、バックアップ許可状態を記録',
    'PS_ON=1確認、D2 → D3 → 共通読出し（D2/D3専用Queryは未定義）',
    'DMM状態と設定を照会、MD?を参考電圧として1回記録',
    'EL全32件・OL全64件：日時とIDを全件読出し',
    '通常10設定項目を同値書戻し：各SP後D5全項目照合＋共通読出し',
    'ERP 0_0 → 1_0 → 0_1 → 1_1 → 元値：各操作後共通読出しと設定照合',
    'CF充電禁止・解除の双方 → 元の禁止状態：各操作後共通読出しと状態照合',
    'PS_ON_BACKUP=0 → BF/BEの双方 → 元の許可状態・設定：各操作後共通読出し',
    'AC_LINK=0のときOUTPUT_RESTART（OR）：共通読出しとRESTART_READY照合',
    'CLEAR_POWER → 共通読出し → CLEAR_BATT → 共通読出し → CLEAR_ALL → 共通読出し',
    'CLEAR_LOG → EL全32件・OL全64件を再読出し',
    '最終D5全26項目を元値と照合 → TEST_END → 最終自己診断・SD・破棄数・IDLE',
    'D0/D5全Queryの実施を確認して1セット完了。次セットがある場合だけ60秒待機',
]


class SequenceRunner(expanded.ExpandedRunner):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        sources = (Path(__file__),Path(expanded.__file__),Path(base.__file__))
        self.result.update(sequence_id=SEQUENCE_ID, profile=SEQUENCE_ID,
            required_read={'DATA':43,'STATUS':37,'INFO':26}, per_set=[],
            source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources})
        self._set_commands = None

    def ask(self,command,expected=None):
        reply = super().ask(command,expected)
        if self._set_commands is not None:
            self._set_commands[command] += 1
        return reply

    def snapshot(self):
        # 全制御の観測点で、D0とD5を必須として全Queryを取得する。
        flags = super().snapshot()
        self.info()
        return flags

    def one_set(self):
        self._set_commands = Counter()
        completed = False
        try:
            super().one_set()
            required = ['DATA_REFRESH','STATUS_REFRESH','INFO_REFRESH']
            required += [name+'?' for name in base.DATA+base.STATUS+base.INFO]
            missing = [command for command in required if not self._set_commands[command]]
            if missing:
                raise base.TrialError('Mandatory read missing: '+','.join(missing))
            completed = True
        finally:
            self.result['per_set'].append(dict(set=self.trial,completed=completed,
                requests=sum(self._set_commands.values()),
                data_refresh=self._set_commands['DATA_REFRESH'],
                status_refresh=self._set_commands['STATUS_REFRESH'],
                info_refresh=self._set_commands['INFO_REFRESH'],
                data_queries=sum(self._set_commands[n+'?'] for n in base.DATA),
                status_queries=sum(self._set_commands[n+'?'] for n in base.STATUS),
                info_queries=sum(self._set_commands[n+'?'] for n in base.INFO)))
            self._set_commands = None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--count',type=int,help='実機実行時は必須。手順表示のみなら既定1')
    parser.add_argument('--execute',action='store_true')
    parser.add_argument('--ate-port',default='COM7')
    parser.add_argument('--interval-seconds',type=float,default=60)
    parser.add_argument('--output-root',type=Path,default=ROOT/'docs/Integration_Sequence/runs')
    args = parser.parse_args(argv)
    if args.count is not None and args.count<1:
        parser.error('--count must be positive')
    if not 0 <= args.interval_seconds < float('inf'):
        parser.error('--interval-seconds must be finite and nonnegative')
    if args.execute and args.count is None:
        parser.error('--execute requires explicit --count')
    if not args.execute:
        print(json.dumps(dict(sequence_id=SEQUENCE_ID,count=args.count or 1,
            interval_seconds=args.interval_seconds,steps=SEQUENCE,
            required_reads={'D0':base.DATA,'D1':base.STATUS,'D5':base.INFO},
            battery='未接続',dmm='参考電圧の記録のみ、値の大小で合否判定しない',
            clear=['CLEAR_POWER','CLEAR_BATT','CLEAR_ALL','CLEAR_LOG'],
            excluded=expanded.EXCLUDED,hardware_sent=False),ensure_ascii=False,indent=2))
        return 0
    # 旧runnerの実績・既定値を変更せず、固定シーケンスだけを指定して呼び出す。
    previous = base.Runner
    try:
        base.Runner = SequenceRunner
        return base.main(['--execute','--count',str(args.count),
            '--ate-port',args.ate_port,'--clear-command','CLEAR_ALL',
            '--interval-seconds',str(args.interval_seconds),'--output-root',str(args.output_root)])
    finally:
        base.Runner = previous


if __name__=='__main__':
    raise SystemExit(main())
