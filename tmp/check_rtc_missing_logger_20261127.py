"""確認専用。Picoへ接続せず、SD入出力前のファイル名拒否をHostで再現する。"""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.logger import Logger, MemorySDSink
from src.sd_sink import FileSDSink
from src.main import FixtureApp

results = []
for command in ('TEST_START', 'LOG_CONT_START'):
    sink = FileSDSink()
    sink.status = 'OK'  # マウント済み条件。名前検証が先なので実ファイルI/Oは発生しない。
    logger = Logger(sd_sink=sink, rtc=None, clock=lambda: 12345)
    base_name = logger._filename()
    requested_name = base_name[:-4] + '_T000001.csv' if command == 'TEST_START' else base_name
    app = FixtureApp(logger=logger)
    response = app.execute_ate_line(command)
    row = dict(command=command, base_name=base_name, base_length=len(base_name),
               requested_name=requested_name, requested_length=len(requested_name),
               accepted_name=sink._log_name(requested_name), response=response,
               logger_status=logger.status(), active=logger.active,
               test_running=logger.test_running, file_open=sink.file is not None,
               log_accepted=logger.log(category='CHECK',event='RTC_NONE'),
               drop_count=logger.drop_count)
    assert not row['accepted_name'] and not row['active'] and not row['file_open']
    assert row['logger_status'] == 'FILENAME'
    assert response == ('OK' if command == 'TEST_START' else 'ERR:FILENAME')
    results.append(row)

memory = Logger(sd_sink=MemorySDSink(), rtc=None, clock=lambda:12345)
assert memory.test_start()  # MemorySDSinkは名前の形式を検証しない。
results.append(dict(control='MemorySDSink',test_start=True,filename=memory.current_filename))
assert FileSDSink._log_name('20261127_123456.csv')
assert FileSDSink._log_name('20261127_123456_T000001.csv')

hashes = {}
for name in ('logger.py','sd_sink.py','main.py','command_dispatcher.py'):
    paths = [ROOT/'src'/name] + [ROOT/'docs/Calibration_AB_Pico_Deployment_20261127_Rev1'/d/'src'/name
                                 for d in ('payload','readback')]
    values = [hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
    assert len(set(values)) == 1, 'current source differs from deployed readback: '+name
    hashes[name] = values[0]
print(json.dumps(dict(results=results,source_payload_readback_hashes=hashes,
                      device_access=False,production_code_changed=False),ensure_ascii=False,indent=2))
