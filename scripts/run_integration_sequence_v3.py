"""継続性を確認するV3。0.1秒／セット間60秒／50セット、timeout時は同じ指令を1回再送。"""
import argparse
from collections import Counter
import datetime as dt
import hashlib
import io
import json
import os
from pathlib import Path
import re
import secrets
import time

import run_integration_expanded_20261128 as expanded
import run_integration_sequence_v2 as v2
import integration_qr_sim_ram as qr

base = expanded.base
ROOT = Path(__file__).resolve().parents[1]
SEQUENCE_ID = 'NF55G_CONTINUITY_RETRY_V3'
INFO_FIELDS = ['FW_REV', 'UNIT_REV', 'UNIT_LOT', 'UNIT_SERIAL'] + list(expanded.PARAMETERS)
STEPS = [
    'TEST_START、自己診断・SD・ログ欠落確認',
    'SC時刻同期、RTC・SD使用量、D0全43/D1全37 Query、D5選択14 Query',
    'D2・D3、D0/D1全Query',
    '疑似QR→実QR_WRITE、D5とUNIT3 Query・生100byte照合→元情報復元・同照合',
    'DMM設定照会と参考値取得、全EL32/OL64の日時・ID',
    '通常10項目の同値SP：D5対象1 Query、D0/D1全Query',
    'ERP4通り＋元値、CF禁止/解除、BE/BFと元状態復元、条件付きOR：D0/D1全Query',
    'CLEAR_POWER/BATT/ALLとD0/D1全Query、CLEAR_LOGと全EL/OL読出し',
    'D5選択14項目元値照合、TEST_END、自己診断・SD・欠落・IDLE確認',
    '次セットがあるときのみ60秒待機。目標50正常完了セット',
]


def persist_json(path, value, clock=time.monotonic, sleep=time.sleep, lock_timeout=2.0):
    temporary = path.with_suffix(path.suffix + '.tmp')
    # Windowsの監視・同期ソフトが一時的に共有Deleteを拒否する場合だけ有界に待つ。
    # ATE指令の再送とは別のファイル保存処理。保存不能を無視して継続はしない。
    deadline = clock() + lock_timeout
    while True:
        try:
            with temporary.open('w', encoding='utf-8') as stream:
                json.dump(value, stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            break
        except PermissionError:
            if clock() >= deadline:
                raise
            sleep(.02)
    while True:
        try:
            temporary.replace(path)
            return
        except PermissionError:
            if clock() >= deadline:
                raise
            sleep(.02)


def ram_source():
    # 同じ名前空間で既存QRとV3拡張を読み込み、Pico側の追加importを不要にする。
    source = Path(qr.__file__).read_text(encoding='utf-8')
    extension = Path(__file__).with_name('integration_retry_ram_v3.py').read_text(encoding='utf-8')
    extension = extension.replace('import integration_qr_sim_ram as qr',
        "class _QRModule: pass\nqr=_QRModule()\nqr.QRSimulation=QRSimulation\nqr.TARGET=TARGET")
    return source + '\n' + extension


class RecoveryLink(v2.PacedLink):
    """旧応答を記録して静穏区間を確認。再送前に別応答の識別とIDLE照会を必須とする。"""
    def __init__(self, inner, port, interval=.1, clock=time.monotonic, sleep=time.sleep):
        super().__init__(inner, interval, clock, sleep)
        self.port = port

    def exchange(self, command, event):
        if self.last_sent is not None:
            deadline = self.last_sent + self.interval
            while True:
                # 同じclock値で残り時間と正負を判断する。境界通過後の負sleepを防ぐ。
                remaining = deadline - self.clock()
                if remaining <= 0:
                    break
                self.sleep(remaining)
        self.inner.idle_check()
        now = self.clock()
        event['send_gap_ms'] = None if self.last_sent is None else (now-self.last_sent)*1000
        event['sent_at'] = dt.datetime.now(base.JST).isoformat()
        self.last_sent = now
        return self.inner.exchange(command, event)

    def recover_boundary(self, event):
        started = last_rx = self.clock()
        raw = bytearray()
        while self.clock() - started < 2.0:
            data = self.port.read(max(1, min(4096, self.port.in_waiting)))
            if data:
                raw.extend(data)
                last_rx = self.clock()
                if len(raw) > 8192:
                    break
            elif self.clock() - last_rx >= .3:
                self.inner.synchronized = True
                event.update(late_rx_hex=raw.hex(), elapsed_ms=(self.clock()-started)*1000)
                return
        event.update(late_rx_hex=raw.hex(), elapsed_ms=(self.clock()-started)*1000)
        self.inner.synchronized = False
        raise base.TrialError('Recovery receive boundary not quiet')

    def mark_unsynchronized(self):
        self.inner.synchronized = False


class SequenceV3(expanded.ExpandedRunner):
    def __init__(self, *args, run_token, checkpoint=None, progress_checkpoint=None, timeout_output=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.run_token = run_token
        self.checkpoint = checkpoint
        self.progress_checkpoint = progress_checkpoint
        self.timeout_output = timeout_output
        self.logical_sequence = 0
        self.set_commands = None
        self.result.update(sequence_id=SEQUENCE_ID, profile=SEQUENCE_ID,
            excluded=[x for x in self.result['excluded'] if x != 'QR/SS'],
            info_query_fields=INFO_FIELDS, qr_trials=[], per_set=[],
            timeout_count=0, timeouts_by_command={}, timeouts_by_command_name={}, timeout_events=[], recovered_commands=0,
            retry_limit=1, retry_count=0, retry_redeliveries=0,
            command_interval_seconds=getattr(self.link, 'interval', .1))
        files = [Path(__file__), Path(expanded.__file__), Path(base.__file__), Path(v2.__file__),
                 Path(qr.__file__), Path(__file__).with_name('integration_retry_ram_v3.py')]
        self.result['source_sha256'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}

    def save(self):
        if self.checkpoint:
            self.checkpoint(self.result)

    def record(self, stream, event):
        if stream is None:
            return
        stream.write(json.dumps(event, ensure_ascii=False) + '\n')
        stream.flush()
        try:
            os.fsync(stream.fileno())
        except (AttributeError, io.UnsupportedOperation):
            pass  # StringIOのMockには実ファイルがない。

    def wire(self, command, attempt, role='COMMAND'):
        event = dict(set=self.trial, sequence=self.logical_sequence, command=command,
                     attempt=attempt, role=role, at=self.now().isoformat())
        self.result['inflight'] = dict(event)
        if self.progress_checkpoint:
            self.progress_checkpoint(dict(phase='SENDING', **event))
        try:
            self.link.idle_check()
            reply = self.link.exchange(command, event)
            event['reply'] = reply
            return reply
        except BaseException as exc:
            event['error'] = repr(exc)
            raise
        finally:
            self.record(self.output, event)
            self.result['last_attempt'] = dict(event)
            self.result['inflight'] = None
            if self.progress_checkpoint:
                self.progress_checkpoint(dict(phase='ATTEMPT_FINISHED', **event))

    @staticmethod
    def timeout_reply(reply):
        return reply.startswith('ERR:') and 'TIMEOUT' in reply.split(':')[1]

    def note_timeout(self, command, attempt, detail):
        item = dict(id=self.result['timeout_count'] + 1, set=self.trial,
                    sequence=self.logical_sequence, command=command, attempt=attempt,
                    at=self.now().isoformat(), detail=detail, outcome='PENDING')
        item['scope'] = 'FIXTURE_TIMEOUT_REPLY' if detail.startswith('ERR:') else 'ATE_RESPONSE_TIMEOUT'
        self.result['timeout_count'] += 1
        counts = self.result['timeouts_by_command']
        counts[command] = counts.get(command, 0) + 1
        names = self.result['timeouts_by_command_name']
        name = command.split(' ', 1)[0]
        names[name] = names.get(name, 0) + 1
        self.result['timeout_events'].append(item)
        self.record(self.timeout_output, dict(event='TIMEOUT', **item))
        print('TIMEOUT set={} command={} attempt={} total={}'.format(
            self.trial, command, attempt, self.result['timeout_count']), flush=True)
        self.save()
        return item

    def outcome(self, items, outcome, detail=None):
        for item in items:
            item.update(outcome=outcome, outcome_at=self.now().isoformat())
            if detail is not None:
                item['outcome_detail'] = detail
            self.record(self.timeout_output, dict(event='OUTCOME', **item))
        self.save()

    def recover(self, command):
        event = dict(set=self.trial, sequence=self.logical_sequence, command=command, role='RECOVERY_BOUNDARY')
        try:
            self.link.recover_boundary(event)
        finally:
            self.record(self.output, event)
        for query, expected in [('*IDN?', 'NF55G_PICO_FIXTURE,Rev.0'),
                                ('COMM_STATUS?', 'OK:state=IDLE')]:
            reply = self.recovery_query(query, 'RECOVERY_PROBE')
            if reply != expected:
                raise base.TrialError('Recovery probe rejected: ' + query + ': ' + reply)
        reply = self.recovery_query('IT_RETRY_ARM ' + self.run_token + ' ' + command.encode('ascii').hex(),
                                    'RECOVERY_ARM')
        if reply not in ('OK:IT_RETRY_ARM:REEXECUTE', 'OK:IT_RETRY_ARM:REDELIVER_ACCEPTED'):
            raise base.TrialError('Retry not armed: ' + reply)
        if reply.endswith(':REDELIVER_ACCEPTED'):
            self.result['retry_redeliveries'] += 1
        self.result['last_retry_mode'] = reply.split(':')[-1]

    def recovery_query(self, command, role):
        try:
            reply = self.wire(command, 1, role)
        except TimeoutError as exc:
            item = self.note_timeout(command, 1, repr(exc))
            self.outcome([item], 'STOPPED', 'Recovery command timeout')
            raise
        if self.timeout_reply(reply):
            item = self.note_timeout(command, 1, reply)
            self.outcome([item], 'STOPPED', 'Recovery command timeout')
        return reply

    def ask(self, command, expected=None):
        self.command = command
        self.logical_sequence += 1
        items = []
        try:
            for attempt in (1, 2):
                try:
                    reply = self.wire(command, attempt)
                    if self.timeout_reply(reply):
                        items.append(self.note_timeout(command, attempt, reply))
                        timed_out = True
                    else:
                        timed_out = False
                except TimeoutError as exc:
                    items.append(self.note_timeout(command, attempt, repr(exc)))
                    timed_out = True
                if timed_out:
                    if attempt == 2:
                        raise base.TrialError('NO_RESPONSE_AFTER_RETRY: ' + command)
                    self.recover(command)
                    self.result['retry_count'] += 1
                    self.save()
                    continue
                if reply.startswith(('ERR:', 'NG')) or expected is not None and reply != expected:
                    raise base.TrialError('Command rejected/mismatch: ' + command + ': ' + reply)
                if items:
                    self.result['recovered_commands'] += 1
                    self.outcome(items, 'RECOVERED', reply)
                if self.set_commands is not None:
                    self.set_commands[command] += 1
                if self.logical_sequence % 300 == 0:
                    print(f'PROGRESS set={self.trial}/{self.count} commands={self.logical_sequence} timeouts={self.result["timeout_count"]}', flush=True)
                return reply
        except BaseException as exc:
            # 未復帰時は基底Runnerによる追加TEST_ENDや新しい製品指令を抑止する。
            self.outcome(items, 'STOPPED', repr(exc))
            self.link.mark_unsynchronized()
            self.result['stop_reason'] = repr(exc)
            self.result['stop_exception'] = dict(type=type(exc).__name__, message=str(exc),
                filename=getattr(exc, 'filename', None), filename2=getattr(exc, 'filename2', None))
            self.save()
            raise

    def info(self, fields=None):
        fields = INFO_FIELDS if fields is None else fields
        self.refresh('INFO_REFRESH')
        values = {}
        for name in fields:
            value = self.ask(name + '?') if name in base.INFO[:10] else self.numeric(name + '?')
            if not value.strip():
                raise base.TrialError('Empty INFO: ' + name)
            values[name] = value
        return values

    def set_parameter(self, item, value, before):
        self.result['parameter_restore_complete'] = False
        self.refresh(f'PARAM_{item}_{value}')
        if self.info([item])[item] != str(value):
            raise base.TrialError('Parameter readback mismatch: ' + item)
        self.snapshot()
        # 非対象欄の逐次照合は省略。選択14項目はセット最終で元値と比較する。
        return dict(before, **{item: str(value)})

    def qr_test(self):
        trial = dict(set=self.trial, restore_verified=False, label=qr.LABEL)
        self.result['qr_trials'].append(trial)
        self.refresh('INFO_REFRESH')
        reply = self.ask('IT_QR_BASELINE ' + self.run_token)
        prefix = 'OK:IT_QR_BASELINE:'
        if not reply.startswith(prefix):
            raise base.TrialError('Missing QR baseline')
        raw = bytes.fromhex(reply[len(prefix):])
        if len(raw) != 100:
            raise base.TrialError('Invalid baseline length')
        trial['baseline_d5_hex'] = raw.hex()
        before = dict(UNIT_REV=raw[6:10].decode('ascii'), UNIT_LOT=raw[10:14].decode('ascii'),
                      UNIT_SERIAL=raw[14:20].decode('ascii'))
        self.save()
        pending = self.ask('QR_SCAN 60000')
        if not pending.startswith('OK:QR_PENDING:'):
            raise base.TrialError('Missing QR acquisition ID')
        token = pending.split(':')[-1]
        trial['acquisition_id'] = token
        self.ask('QR_GET? ' + token, 'OK:QR_GET:' + token + ':' + qr.LABEL)
        self.ask('QR_DATA? ' + token, 'OK:QR_DATA:' + token + ':' + qr.TARGET.hex())
        self.ask('QR_WRITE ' + token, 'OK:QR_WRITE:' + token)
        trial['write_completed'] = True
        if self.info(list(before)) != dict(UNIT_REV='A03 ', UNIT_LOT='2601', UNIT_SERIAL='000002'):
            raise base.TrialError('QR selected INFO mismatch')
        self.ask('IT_QR_WRITTEN_VERIFY ' + self.run_token, 'OK')
        trial['write_readback_verified'] = True
        self.refresh('IT_QR_RESTORE ' + self.run_token)
        if self.info(list(before)) != before:
            raise base.TrialError('QR original UNIT not restored')
        self.ask('IT_QR_VERIFY ' + self.run_token, 'OK')
        trial['restore_verified'] = True
        self.ask('QR_CANCEL', 'OK')
        self.snapshot()

    def one_set(self):
        self.set_commands = Counter()
        completed = False
        try:
            self.end_attempted = False
            self.active = True
            self.ask('TEST_START', 'OK')
            self.check_local()
            self.refresh('CLOCK_SYNC ' + self.now().strftime('%y%m%d%H%M%S'))
            self.ask('RTC_CHECK?', 'OK')
            for command, fmt in [('RTC_DATE?', '%Y%m%d'), ('RTC_TIME?', '%H%M%S'), ('RTC_DATETIME?', '%Y%m%d_%H%M%S')]:
                dt.datetime.strptime(self.ask(command), fmt)
            usage = re.fullmatch(r'(\d+)/(\d+)/(\d+\.\d{3})%', self.ask('SD_USAGE?'))
            if not usage or not 0 <= int(usage[1]) <= int(usage[2]) or int(usage[2]) == 0 or not 0 <= float(usage[3]) <= 100:
                raise base.TrialError('Invalid SD usage')
            flags = self.snapshot()
            original_flags = dict(flags)
            original_info = self.info()
            self.result['last_original_info'] = original_info
            original_erp = flags['BURST'] + '_' + flags['PS_OFF_CHARGE']
            self.result.update(last_original_erp=original_erp, erp_restored=True)
            self.save()
            if flags['PS_ON'] != '1':
                raise base.TrialError('PS_ON=1 required')
            self.refresh('D2_REFRESH')
            self.refresh('D3_REFRESH')
            self.snapshot()
            self.qr_test()
            super().meter()
            self.histories()
            for item, maximum in expanded.PARAMETERS.items():
                raw = original_info[item]
                if not raw.isdecimal() or not 0 <= int(raw) <= maximum:
                    self.skip('PARAM_' + item, 'Current value outside supported range; unchanged')
                    continue
                self.set_parameter(item, int(raw), original_info)
                self.result['parameter_restore_complete'] = True
            self.result['erp_restored'] = False
            for setting in base.ERP + (original_erp,):
                self.erp(setting)
            self.result['erp_restored'] = True
            old_off = original_flags['CHARGE_OFF_STATUS']
            self.result['charge_restore_complete'] = False
            sequence = [('CHARGE_OFF_CLEAR','0'), ('CHARGE_OFF','1')] if old_off == '1' else [('CHARGE_OFF','1'), ('CHARGE_OFF_CLEAR','0')]
            for command, expected in sequence:
                self.refresh(command)
                if self.snapshot()['CHARGE_OFF_STATUS'] != expected:
                    raise base.TrialError('Charge flag readback mismatch')
            self.result['charge_restore_complete'] = True
            self.result['backup_restore_complete'] = False
            current = original_info
            if current['PS_ON_BACKUP'] != '0':
                current = self.set_parameter('PS_ON_BACKUP', 0, current)
            sequence = [('BACKUP_OFF','0'), ('BACKUP_ENABLE','1')] if original_flags['BACKUP_READY'] == '1' else [('BACKUP_ENABLE','1'), ('BACKUP_OFF','0')]
            for command, expected in sequence:
                self.refresh(command)
                if self.snapshot()['BACKUP_READY'] != expected:
                    raise base.TrialError('Backup flag readback mismatch')
            if current != original_info:
                self.set_parameter('PS_ON_BACKUP', int(original_info['PS_ON_BACKUP']), current)
            self.result.update(parameter_restore_complete=True, backup_restore_complete=True)
            if original_info['AC_LINK'] == '0':
                self.refresh('OUTPUT_RESTART')
                if self.snapshot()['RESTART_READY'] != '1':
                    raise base.TrialError('OR readback mismatch')
            else:
                self.skip('OUTPUT_RESTART', 'AC_LINK enabled; unchanged')
            for command in ('CLEAR_POWER', 'CLEAR_BATT', 'CLEAR_ALL'):
                self.refresh(command)
                self.snapshot()
            self.refresh('CLEAR_LOG')
            self.histories()
            if self.info() != original_info:
                raise base.TrialError('Final selected INFO differs from original')
            self.end_attempted = True
            self.ask('TEST_END', 'OK')
            self.active = False
            self.check_local(final=True)
            self.ask('COMM_STATUS?', 'OK:state=IDLE')
            required = ['DATA_REFRESH', 'STATUS_REFRESH', 'INFO_REFRESH'] + [n+'?' for n in base.DATA+base.STATUS+INFO_FIELDS]
            if any(not self.set_commands[c] for c in required):
                raise base.TrialError('Mandatory read missing')
            completed = True
        finally:
            counts = self.set_commands
            self.result['per_set'].append(dict(set=self.trial, completed=completed,
                requests=sum(counts.values()), data_refresh=counts['DATA_REFRESH'],
                status_refresh=counts['STATUS_REFRESH'], info_refresh=counts['INFO_REFRESH'],
                info_queries=sum(counts[n+'?'] for n in base.INFO)))
            self.set_commands = None
            if completed:
                self.result['completed_sets'] = self.trial
            self.save()

    def run(self):
        self.save()
        result = super().run()
        self.save()
        return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--count', type=int, default=50)
    parser.add_argument('--command-interval-seconds', type=float, default=.1)
    parser.add_argument('--interval-seconds', type=float, default=60)
    parser.add_argument('--ate-port', default='COM7')
    parser.add_argument('--parent-port', default='COM6')
    parser.add_argument('--output-root', type=Path, default=ROOT/'docs/Integration_Sequence/V3/runs')
    args = parser.parse_args(argv)
    if args.count < 1 or not 0 < args.command_interval_seconds < float('inf') or not 0 <= args.interval_seconds < float('inf'):
        parser.error('invalid count/interval')
    if not args.execute:
        print(json.dumps(dict(sequence_id=SEQUENCE_ID, count=args.count, command_interval_seconds=args.command_interval_seconds,
            interval_seconds=args.interval_seconds, retry_limit=1, info_fields=INFO_FIELDS,
            steps=STEPS, hardware_sent=False), ensure_ascii=False, indent=2))
        return 0
    import serial
    args.output_root.mkdir(parents=True, exist_ok=True)
    out = args.output_root/dt.datetime.now(base.JST).strftime('run_%Y%m%d_%H%M%S_%f')
    out.mkdir()
    token = secrets.token_hex(12)
    result = dict(status='STOPPED', sequence_id=SEQUENCE_ID, planned_sets=args.count, completed_sets=0)
    installed = False
    print('Records: ' + str(out), flush=True)
    checkpoint = lambda value: persist_json(out/'result.json', value)
    try:
        v2.manage_ram(args.parent_port, ram_source(), token, 'install', out/'ram_install.json')
        installed = True
        print('COM6_RELEASED: RAM harness installed; ATE test starting', flush=True)
        with (out/'ate.jsonl').open('x', encoding='utf-8') as log, (out/'timeouts.jsonl').open('x', encoding='utf-8') as timeout_log:
            with serial.Serial(args.ate_port,57600,timeout=.05,write_timeout=1) as port:
                assert not port.read(4096), 'Preexisting ATE output'
                link = RecoveryLink(base.AteLink(port), port, args.command_interval_seconds)
                runner = SequenceV3(link, log, 'CLEAR_ALL', count=args.count, interval=args.interval_seconds,
                    run_token=token, checkpoint=checkpoint,
                    progress_checkpoint=lambda event: persist_json(out/'progress.json', event), timeout_output=timeout_log)
                result = runner.result
                runner.run()
    except (Exception, KeyboardInterrupt) as exc:
        result.update(status='STOPPED', error=repr(exc))
    finally:
        result.update(ate_port=args.ate_port, parent_port=args.parent_port, ram_token=token,
                      command_interval_seconds=args.command_interval_seconds, interval_seconds=args.interval_seconds)
        checkpoint(result)
        if installed:
            try:
                v2.manage_ram(args.parent_port, '', token, 'detach', out/'ram_detach.json')
            except Exception as exc:
                result['ram_detach_error'] = repr(exc)
        checkpoint(result)
    print(result['status'] + ': ' + str(out), flush=True)
    return 0 if result['status']=='SEQUENCE_COMPLETE' and 'ram_detach_error' not in result else 1


if __name__ == '__main__':
    raise SystemExit(main())
