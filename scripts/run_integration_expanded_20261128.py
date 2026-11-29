"""バッテリ未接続条件の統合試験Rev.1。制御と全Queryを反復する。"""
import argparse
import datetime as dt
from decimal import Decimal
import json
from pathlib import Path
import re
import sys

import run_integration_endurance_20261128 as base

ROOT = Path(__file__).resolve().parents[1]
PARAMETERS = {
    'PS_ON_BACKUP': 1, 'AC_LINK': 1, 'AUTO_CHARGE': 3, 'EVENT_ENABLE': 1,
    'MAX_BACKUP_TIME': 14, 'MIN_BACKUP_TIME': 254, 'RESTART_TIME': 254,
    'BATT_LOW_THD': 100, 'BATT_CAP_MAH': 65534, 'BATT_CAP_WH': 254,
}
EXCLUDED = ['QR/SS', 'AD/AR/CAL', 'FU', 'D4', 'LIFE_SET', 'PARAM_RESET',
            'BATT_CHECK_START/STOP', 'CHARGE_ON/CHARGE_ON_STOP']


class ExpandedRunner(base.Runner):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.result.update(profile='EXPANDED_REV1_NO_BATTERY', excluded=EXCLUDED,
                           skipped=[], parameter_restore_complete=True,
                           charge_restore_complete=True, backup_restore_complete=True)

    def skip(self, command, reason):
        self.result['skipped'].append(dict(set=self.trial, command=command, reason=reason))

    def data(self):
        self.refresh('DATA_REFRESH')
        values = {}
        for name in base.DATA:
            if name in ('NF55_DATE','NF55_TIME','NF55_DATETIME'):
                value = self.ask(name+'?')
                fmt = {'NF55_DATE':'%Y%m%d','NF55_TIME':'%H%M%S',
                       'NF55_DATETIME':'%Y%m%d_%H%M%S'}[name]
                dt.datetime.strptime(value, fmt)
            else:
                value = self.numeric(name+'?')
            values[name] = value
        return values

    def status(self):
        self.refresh('STATUS_REFRESH')
        return self.flags()

    def info(self):
        self.refresh('INFO_REFRESH')
        values = {}
        for index, name in enumerate(base.INFO):
            value = self.ask(name+'?') if index < 10 else self.numeric(name+'?')
            if not value.strip():
                raise base.TrialError('Empty INFO field: '+name)
            values[name] = value
        return values

    def snapshot(self):
        self.data()
        return self.status()

    def set_parameter(self, item, value, before):
        self.result['parameter_restore_complete'] = False
        self.refresh(f'PARAM_{item}_{value}')
        after = self.info()
        expected = dict(before)
        expected[item] = str(value)
        if after != expected:
            raise base.TrialError('Parameter readback/non-target mismatch: '+item)
        self.snapshot()
        return after

    def histories(self):
        # 明示Refreshごとに8件×日時/IDを問い合わせ、全96履歴を取得する。
        for kind, total in (('EL',32),('OL',64)):
            for start in range(1,total+1,8):
                self.refresh(f'{kind}_REFRESH_{start:02d}')
                for index in range(start,start+8):
                    stamp = self.ask(f'{kind}_{index:02d}_DATEHOUR?')
                    if not re.fullmatch(r'\d{8}', stamp):
                        raise base.TrialError('Invalid history datetime: '+stamp)
                    value = self.numeric(f'{kind}_{index:02d}_ID?')
                    if not value.isdecimal() or not 0 <= int(value) <= 255:
                        raise base.TrialError('Invalid history ID: '+value)

    def meter(self):
        host = self.ask('HOST_INFO? METER')
        if not host.startswith('OK:HOST_INFO:') or not host.endswith(':READY'):
            raise base.TrialError('DMM HOST not READY')
        for query, expected in (('F?','F01'),('INIC?','INIC1'),('TRS?','TRS0'),('H?','H0')):
            if base.decode_meter(self.ask('EXT_QUERY 2500 '+query)) != expected:
                raise base.TrialError('Unexpected DMM setting: '+query)
            self.sleep(0.02)
        meter_range = base.decode_meter(self.ask('EXT_QUERY 2500 R?'))
        if meter_range not in ('R3','R5'):
            raise base.TrialError('DMM range must be R3/R5')
        self.sleep(0.02)
        raw = base.decode_meter(self.ask('EXT_QUERY 10000 MD?'))
        if not base.NUMBER.fullmatch(raw) or not Decimal(raw).is_finite():
            raise base.TrialError('Invalid DMM reference reading')
        self.result['measurements'].append(dict(set=self.trial,raw=raw,
            volts=str(Decimal(raw)),millivolts=str(Decimal(raw)*1000),range=meter_range))

    def erp(self, setting):
        self.refresh('ERP_SET_'+setting)
        flags = self.snapshot()
        if (flags['BURST'],flags['PS_OFF_CHARGE']) != tuple(setting.split('_')):
            raise base.TrialError('ERP readback mismatch: '+setting)

    def one_set(self):
        self.end_attempted = False
        self.active = True
        self.ask('TEST_START','OK')
        self.check_local()
        self.refresh('CLOCK_SYNC '+self.now().strftime('%y%m%d%H%M%S'))
        self.ask('RTC_CHECK?','OK')
        for command, fmt in (('RTC_DATE?','%Y%m%d'),('RTC_TIME?','%H%M%S'),
                             ('RTC_DATETIME?','%Y%m%d_%H%M%S')):
            dt.datetime.strptime(self.ask(command),fmt)
        usage = self.ask('SD_USAGE?')
        match = re.fullmatch(r'(\d+)/(\d+)/(\d+\.\d{3})%',usage)
        if not match or not 0 <= int(match[1]) <= int(match[2]) or int(match[2]) == 0 or not 0 <= Decimal(match[3]) <= 100:
            raise base.TrialError('Invalid SD usage response: '+usage)
        flags = self.snapshot()
        original_flags = dict(flags)
        original_info = self.info()
        self.result['last_original_info'] = original_info
        original_erp = flags['BURST']+'_'+flags['PS_OFF_CHARGE']
        self.result['last_original_erp'] = original_erp
        if flags['PS_ON'] != '1':
            raise base.TrialError('PS_ON=1 required for expanded test')
        self.refresh('D2_REFRESH')
        self.refresh('D3_REFRESH')
        self.snapshot()
        self.meter()
        self.histories()

        # 既知の通常10項目だけを同値で書戻す。保護設定/寿命情報は扱わない。
        for item, maximum in PARAMETERS.items():
            raw = original_info[item]
            if not raw.isdecimal() or not 0 <= int(raw) <= maximum:
                self.skip('PARAM_'+item, 'Current value outside supported range; unchanged')
                continue
            self.set_parameter(item,int(raw),original_info)
            self.result['parameter_restore_complete'] = True

        self.result['erp_restored'] = False
        for setting in base.ERP:
            self.erp(setting)
        self.erp(original_erp)
        self.result['erp_restored'] = True

        # CFの禁止/解除を両方送り、元の禁止状態へ戻す。CN/BCは送信しない。
        old_off = original_flags['CHARGE_OFF_STATUS']
        charge_sequence = (('CHARGE_OFF_CLEAR','0'),('CHARGE_OFF','1')) if old_off=='1' else (
            ('CHARGE_OFF','1'),('CHARGE_OFF_CLEAR','0'))
        self.result['charge_restore_complete'] = False
        for command, expected in charge_sequence:
            self.refresh(command)
            flags = self.snapshot()
            if flags['CHARGE_OFF_STATUS'] != expected:
                raise base.TrialError('CHARGE_OFF_STATUS mismatch: '+command)
            self.info()
        if self.info() != original_info:
            raise base.TrialError('CF clear did not restore INFO settings')
        self.result['charge_restore_complete'] = True

        # 原典p.23の条件に合わせ、PS_ON_BACKUPを明示0→BE/BF→元値復元。
        self.result['backup_restore_complete'] = False
        current = original_info
        if current['PS_ON_BACKUP'] != '0':
            current = self.set_parameter('PS_ON_BACKUP',0,current)
        sequence = (('BACKUP_OFF','0'),('BACKUP_ENABLE','1')) if original_flags['BACKUP_READY']=='1' else (
            ('BACKUP_ENABLE','1'),('BACKUP_OFF','0'))
        for command, expected in sequence:
            self.refresh(command)
            flags = self.snapshot()
            if flags['BACKUP_READY'] != expected:
                raise base.TrialError('BACKUP_READY mismatch: '+command)
        if current != original_info:
            current = self.set_parameter('PS_ON_BACKUP',int(original_info['PS_ON_BACKUP']),current)
        if current != original_info:
            raise base.TrialError('Failed to restore PS_ON_BACKUP')
        self.result['parameter_restore_complete'] = True
        self.result['backup_restore_complete'] = True

        # ORはAC_LINK無効時に使用。出力停止を起こす停電操作は行わない。
        if original_info['AC_LINK']=='0':
            self.refresh('OUTPUT_RESTART')
            flags = self.snapshot()
            if flags['RESTART_READY'] != '1':
                raise base.TrialError('OUTPUT_RESTART readback mismatch')
        else:
            self.skip('OUTPUT_RESTART','AC_LINK is enabled; setting unchanged')

        # 既に承認された全体消去の範囲内で、電源/電池/全体の入口も確認。
        for command in ('CLEAR_POWER','CLEAR_BATT',self.clear_command):
            self.refresh(command)
            self.snapshot()
        self.refresh('CLEAR_LOG')
        self.histories()
        if self.info() != original_info:
            raise base.TrialError('Final INFO differs from original')
        self.end_attempted = True
        self.ask('TEST_END','OK')
        self.active = False
        self.check_local(final=True)
        self.ask('COMM_STATUS?','OK:state=IDLE')


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if '--execute' not in args:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('--count',type=int,default=10)
        parser.add_argument('--interval-seconds',type=float,default=60)
        parsed, _ = parser.parse_known_args(args)
        print(json.dumps(dict(profile='EXPANDED_REV1_NO_BATTERY',count=parsed.count,
            interval_seconds=parsed.interval_seconds,parameters=list(PARAMETERS),
            controls=['SC','ERP all four + restore','CF on/off + restore',
                      'PS_ON_BACKUP=0; BF/BE; original setting restore','OR (AC_LINK=0)',
                      'CD power/battery/all','CL'],
            queries='All DATA/STATUS after each control; all INFO after each SP; all 96 EL/OL before and after CL',
            excluded=EXCLUDED,hardware_sent=False),ensure_ascii=False,indent=2))
        return 0
    if '--output-root' not in args:
        args += ['--output-root',str(ROOT/'docs/Integration_Endurance_20261128_Rev1/runs')]
    base.Runner = ExpandedRunner
    return base.main(args)


if __name__ == '__main__':
    raise SystemExit(main())
