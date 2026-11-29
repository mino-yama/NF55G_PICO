"""NF55G統合試験: 校正・QRを除く10セット。既定は送信しない手順表示。"""

import argparse
import datetime as dt
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re
import time


ROOT = Path(__file__).resolve().parents[1]
JST = dt.timezone(dt.timedelta(hours=9))
DATA = '''NF55_DATE NF55_TIME NF55_DATETIME VOUT12 IOUT12 BATT_VOLT CHG_VOLT
CHG_CURR BATT_CURR BATT_SOC_WH BATT_SOC_MAH BATT_TEMP ADU_TEMP BBU_TEMP FAN_RPM
FAN_LEVEL AC_OFF_HOUR PS_OFF_HOUR AVE_OFF_TEMP OFF_CHARGE_HOUR AVE_CHARGE_TEMP
OFF_CHARGE OFF_BATT_DEG CHARGE_DATA CHARGE_END LIFE_BATT_CHARGE LIFE_BATT_TEMP
LIFE_BATT_DEG TOTAL_ADU_TEMP TOTAL_ADU_HOUR AC_FAIL_COUNT AC_LOW_COUNT BACKUP_COUNT
BATT_DEG_TOTAL TOTAL_BATT_HOUR BATT_DISCHARGE_COUNT BATT_CHARGE_COUNT
BATT_TTL_DISCHARGE BATT_TTL_CHARGE TOTAL_BATT_TEMP BATT_TEMP_AVE BATT_TEMP_MAX
BATT_TEMP_MIN'''.split()
STATUS = '''PS_ON BURST_ON BURST PS_OFF_CHARGE RESTART_READY BACKUP_READY
CHARGE_READY BATT_CHECK_RUN CHARGE_OFF_STATUS CHARGE_ON_STATUS BATT_ON BATT_LOW
S_CHARGE_ON CHARGE_OK CHARGER_ON FAN_WNG ADU_TEMP_WNG OC_OFF_H PFC_OV FAN_FAIL
BBU_TEMP_WNG BBU_FAIL CHG_LV CHG_OV CHG_OC BATT_TEMP_WNG BATT_TEMP_ALM BATT_LV
BATT_OV BATT_LIFE BATT_MCN BATT_P_FAIL BATT_DCN 12V_OV 12V_LV 12V_OC
12V_OC_OFF_L'''.split()
INFO = '''FW_REV UNIT_REV UNIT_LOT UNIT_SERIAL ADU_REV ADU_LOT ADU_SERIAL
BBU_REV BBU_LOT BBU_SERIAL PS_ON_BACKUP AC_LINK AUTO_CHARGE EVENT_ENABLE
MAX_BACKUP_TIME MIN_BACKUP_TIME RESTART_TIME BATT_LOW_THD BATT_CAP_MAH
BATT_CAP_WH CHG_IR_THD BATT_WNG_THD BATT_ALM_THD ADU_TEMP_THD BBU_TEMP_THD
FAN_WNG_THD'''.split()
ERP = ('0_0', '1_0', '0_1', '1_1')
CLEARS = ('CLEAR_ALL', 'CLEAR_POWER', 'CLEAR_BATT')
NUMBER = re.compile(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?')


class TrialError(RuntimeError):
    pass


def decode_meter(reply):
    match = re.fullmatch(r'OK:EXT_RX:(\d+):([0-9A-F]*)', reply)
    if not match or len(match[2]) != int(match[1]) * 2:
        raise TrialError('Invalid meter envelope')
    try:
        return bytes.fromhex(match[2]).decode('ascii').strip()
    except (ValueError, UnicodeError) as exc:
        raise TrialError('Invalid meter ASCII') from exc


class AteLink:
    """ATE UARTだけを操作する。REPL中断、再送、自動復旧は行わない。"""

    def __init__(self, port, timeout=12.0):
        self.port = port
        self.timeout = timeout
        self.synchronized = True

    def exchange(self, command, event):
        self.synchronized = False
        raw = bytearray()
        tx = command.encode('ascii') + b'\r'
        event['tx_hex'] = tx.hex()
        started = time.monotonic()
        try:
            if self.port.write(tx) != len(tx):
                raise TrialError('Incomplete ATE write')
            deadline = started + self.timeout
            while time.monotonic() < deadline:
                part = self.port.read(1)
                raw.extend(part)
                if part == b'\r':
                    reply = raw[:-1].decode('ascii')
                    # 現行FWの応答終端はCR。余分な出力は次要求の前に検出する。
                    if not reply or any(ord(c) < 32 or ord(c) > 126 for c in reply):
                        raise TrialError('Invalid ATE response line')
                    self.synchronized = True
                    return reply
                if len(raw) > 4096:
                    raise TrialError('Oversized ATE response')
            raise TimeoutError('ATE response timeout; no further commands sent')
        finally:
            event['raw_hex'] = raw.hex()
            event['elapsed_ms'] = round((time.monotonic() - started) * 1000, 3)

    def idle_check(self):
        if self.port.in_waiting:
            self.synchronized = False
            raise TrialError('Unsolicited/extra ATE bytes; serial synchronization lost')


class Runner:
    def __init__(self, link, output, clear_command, count=10, interval=60,
                 sleep=time.sleep, now=lambda: dt.datetime.now(JST)):
        self.link, self.output = link, output
        self.clear_command = clear_command
        self.count, self.interval = count, interval
        self.sleep, self.now = sleep, now
        self.trial = 0
        self.active = False
        self.end_attempted = False
        self.command = None
        self.result = dict(status='STOPPED', planned_sets=count, completed_sets=0,
                           interval_seconds=interval, clear_command=clear_command,
                           d2_d3_queries='UNDEFINED_NOT_SENT', dmm_role='REFERENCE_VOLTAGE_ONLY',
                           started=now().isoformat(), measurements=[])

    def ask(self, command, expected=None):
        self.command = command
        event = dict(set=self.trial, at=self.now().isoformat(), command=command)
        try:
            self.link.idle_check()
            reply = self.link.exchange(command, event)
            event['reply'] = reply
            if reply.startswith(('ERR:', 'NG')):
                raise TrialError(f'{command}: {reply}')
            if expected is not None and reply != expected:
                raise TrialError(f'{command}: expected {expected!r}, received {reply!r}')
            return reply
        except BaseException as exc:
            event['error'] = repr(exc)
            raise
        finally:
            self.output.write(json.dumps(event, ensure_ascii=False) + '\n')
            self.output.flush()

    def numeric(self, command):
        value = self.ask(command)
        if not NUMBER.fullmatch(value) or not Decimal(value).is_finite():
            raise TrialError(f'{command}: invalid numeric value {value!r}')
        return value

    def flags(self, fields=STATUS):
        values = {}
        for field in fields:
            value = self.ask(field + '?')
            if value not in ('0', '1'):
                raise TrialError(f'{field}: invalid flag {value!r}')
            values[field] = value
        return values

    def refresh(self, command):
        self.ask(command, 'OK')
        # 次のNF55G Transactionより前に直前の再送回数を保存する。
        retry = self.ask('RETRY_COUNT?')
        if not re.fullmatch(r'OK:cmd=\d+,rsp=\d+', retry):
            raise TrialError('Invalid retry diagnostics')

    def check_local(self, final=False):
        check = self.ask('PICO_SELF_CHECK?')
        fields = set(check.partition(':')[2].split(';'))
        required = {'ATE_UART=OK', 'NF55_UART=OK', 'RTC=OK', 'LOGGER=OK'}
        if final:
            required |= {'TEST_LOGGER=OK', 'TEST_LOG_DROP=OK'}
        if not check.startswith('OK:') or not required <= fields:
            raise TrialError('Self check missing required OK fields: ' + check)
        self.ask('SD_STATUS?', 'OK')
        self.ask('LOG_DROP_COUNT?', self.drop_baseline)

    def erp(self, setting):
        self.refresh('ERP_SET_' + setting)
        self.refresh('STATUS_REFRESH')
        flags = self.flags(('BURST', 'PS_OFF_CHARGE'))
        if (flags['BURST'], flags['PS_OFF_CHARGE']) != tuple(setting.split('_')):
            raise TrialError('ERP readback mismatch: ' + setting)

    def one_set(self):
        self.end_attempted = False
        # START応答を失った場合も開始済みの可能性をPC記録へ残す。
        self.active = True
        self.ask('TEST_START', 'OK')
        self.check_local()
        self.refresh('CLOCK_SYNC ' + self.now().strftime('%y%m%d%H%M%S'))
        self.ask('RTC_CHECK?', 'OK')
        stamp = self.ask('RTC_DATETIME?')
        try:
            dt.datetime.strptime(stamp, '%Y%m%d_%H%M%S')
        except ValueError as exc:
            raise TrialError('Invalid RTC datetime') from exc
        self.refresh('DATA_REFRESH')
        for name in DATA:
            if name in ('NF55_DATE', 'NF55_TIME', 'NF55_DATETIME'):
                value = self.ask(name + '?')
                fmt = {'NF55_DATE': '%Y%m%d', 'NF55_TIME': '%H%M%S',
                       'NF55_DATETIME': '%Y%m%d_%H%M%S'}[name]
                dt.datetime.strptime(value, fmt)
            else:
                self.numeric(name + '?')
        self.refresh('STATUS_REFRESH')
        flags = self.flags()
        original = flags['BURST'] + '_' + flags['PS_OFF_CHARGE']
        self.result['last_original_erp'] = original
        self.result['erp_restored'] = True
        # D2の既知の実機受付条件を満たさない場合は推測で強行しない。
        if flags['PS_ON'] != '1':
            raise TrialError('D2 requires PS_ON=1 for this trial plan')
        self.refresh('D2_REFRESH')
        self.refresh('D3_REFRESH')
        self.refresh('INFO_REFRESH')
        for index, name in enumerate(INFO):
            if index < 10:
                if not self.ask(name + '?').strip():
                    raise TrialError('Empty manufacturing info: ' + name)
            else:
                self.numeric(name + '?')
        # 現在のDMM設定を照会し、レンジや測定方式を自動変更しない。
        for query, expected in (('F?', 'F01'), ('INIC?', 'INIC1'),
                                ('TRS?', 'TRS0'), ('H?', 'H0')):
            if decode_meter(self.ask('EXT_QUERY 2500 ' + query)) != expected:
                raise TrialError('Unexpected DMM setting: ' + query)
            self.sleep(0.02)
        meter_range = decode_meter(self.ask('EXT_QUERY 2500 R?'))
        if meter_range not in ('R3', 'R5'):
            raise TrialError('DMM range must be R3 or R5')
        self.sleep(0.02)
        raw = decode_meter(self.ask('EXT_QUERY 10000 MD?'))
        if not NUMBER.fullmatch(raw):
            raise TrialError('Invalid DMM reading: ' + raw)
        try:
            voltage = Decimal(raw)
            if not voltage.is_finite():
                raise InvalidOperation
        except InvalidOperation as exc:
            raise TrialError('Nonfinite DMM value') from exc
        self.result['measurements'].append(dict(set=self.trial, raw=raw,
            volts=str(voltage), millivolts=str(voltage * 1000), range=meter_range))
        self.result['erp_restored'] = False
        for setting in ERP:
            self.erp(setting)
        self.erp(original)
        self.result['erp_restored'] = True
        self.refresh(self.clear_command)
        self.refresh('CLEAR_LOG')
        self.end_attempted = True
        self.ask('TEST_END', 'OK')
        self.active = False
        self.check_local(final=True)
        self.ask('COMM_STATUS?', 'OK:state=IDLE')

    def run(self):
        try:
            if self.clear_command not in CLEARS:
                raise TrialError('Explicit data clear selection required')
            self.ask('*IDN?', 'NF55G_PICO_FIXTURE,Rev.0')
            self.ask('COMM_STATUS?', 'OK:state=IDLE')
            self.drop_baseline = self.numeric('LOG_DROP_COUNT?')
            if not self.drop_baseline.isdecimal():
                raise TrialError('Invalid log drop count')
            for self.trial in range(1, self.count + 1):
                self.one_set()
                self.result['completed_sets'] = self.trial
                print(f'{self.trial}/{self.count} sets complete', flush=True)
                if self.trial < self.count:
                    self.sleep(self.interval)
            self.result['status'] = 'SEQUENCE_COMPLETE'
        except (Exception, KeyboardInterrupt) as exc:
            self.result.update(error=repr(exc), stopped_set=self.trial,
                               failed_command=self.command)
            # 完成した応答で同期が保たれる場合だけ、終了処理を一回要求する。
            # PC受信timeout後は遅着と混同するため、TEST_ENDも送らない。
            if self.active and not self.end_attempted and self.link.synchronized:
                self.end_attempted = True
                try:
                    self.ask('TEST_END', 'OK')
                    self.active = False
                    self.result['cleanup'] = 'TEST_END_OK'
                except (Exception, KeyboardInterrupt) as end_exc:
                    self.result['cleanup'] = repr(end_exc)
        finally:
            self.result['test_may_be_active'] = self.active
            self.result['ended'] = self.now().isoformat()
        return self.result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--ate-port', help='専用ATE UART。PicoのUSB REPL COM6は指定しない')
    parser.add_argument('--clear-command', choices=CLEARS)
    parser.add_argument('--count', type=int, default=10)
    parser.add_argument('--interval-seconds', type=float, default=60)
    parser.add_argument('--output-root', type=Path, default=ROOT/'docs/Integration_Endurance_20261128_Rev0/runs')
    args = parser.parse_args(argv)
    if args.count < 1 or args.interval_seconds < 0 or not args.interval_seconds < float('inf'):
        parser.error('count must be positive; interval must be finite and nonnegative')
    if not args.execute:
        print(json.dumps(dict(count=args.count, interval_seconds=args.interval_seconds,
            sequence=['TEST_START', 'SELF_CHECK', 'CLOCK_SYNC <PC JST>', 'RTC_CHECK',
                      'D0 + all DATA queries', 'D1 + all STATUS queries',
                      'D2 (no dedicated query)', 'D3 (no dedicated query)',
                      'D5 + all INFO queries', 'DMM settings query + MD? reference only',
                      'ERP 00/10/01/11 + D1/readback + original ERP restore',
                      args.clear_command or '<SELECT CLEAR_ALL/POWER/BATT>',
                      'CLEAR_LOG', 'TEST_END', 'final SELF_CHECK/SD/drop/COMM'],
            hardware_sent=False), ensure_ascii=False, indent=2))
        return 0
    if not args.ate_port or not args.clear_command:
        parser.error('--execute requires --ate-port and --clear-command')
    import serial
    args.output_root.mkdir(parents=True, exist_ok=True)
    out = args.output_root / dt.datetime.now(JST).strftime('run_%Y%m%d_%H%M%S_%f')
    out.mkdir()
    result = dict(status='STOPPED', completed_sets=0)
    print('Records: ' + str(out), flush=True)
    try:
        with (out/'ate.jsonl').open('x', encoding='utf-8') as log:
            with serial.Serial(args.ate_port, 57600, timeout=0.05, write_timeout=1,
                               bytesize=8, parity='N', stopbits=1) as port:
                link = AteLink(port)
                # 受信残留は捨てずに失敗として保存する。
                initial = port.read(4096)
                if initial:
                    raise TrialError('Preexisting ATE output: ' + initial.hex())
                runner = Runner(link, log, args.clear_command, args.count, args.interval_seconds)
                result = runner.run()
    except (Exception, KeyboardInterrupt) as exc:
        result.update(error=repr(exc))
    finally:
        result.update(ate_port=args.ate_port, baud=57600, response_terminator='CR',
                      hardware_validation='NOT_ESTABLISHED_BY_SCRIPT_CREATION')
        (out/'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(result['status'] + ': ' + str(out), flush=True)
    return 0 if result['status'] == 'SEQUENCE_COMPLETE' else 1


if __name__ == '__main__':
    raise SystemExit(main())
