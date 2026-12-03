"""AD mA/mV改版を固定し、配布内容そのものでHost/Mock回帰する。"""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
REV = 'NF55G_Pico_20261202_AD_milli_Rev0'
STAGE = OUT / REV
STAGE.mkdir(exist_ok=True)
files = []
for p in sorted((ROOT / 'src').glob('*.py')):
    files.append((p, 'src/' + p.name))
for source, target in [('firmware/main.py','main.py'), ('calibration_limits.py','calibration_limits.py'), ('manufacturing_parameters.py','manufacturing_parameters.py')]:
    files.append((ROOT / source, target))
entries = []
for source, target in files:
    data = source.read_bytes()
    compile(data, target, 'exec')
    dest = STAGE / 'source_snapshot' / target
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    entries.append({'path':target,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
for name in ('calibration_write.py','calibration_guard.py'):
    dest = STAGE / 'payload' / 'src' / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(STAGE / 'source_snapshot' / 'src' / name, dest)
shutil.copytree(ROOT / 'tests', STAGE / 'tests', ignore=shutil.ignore_patterns('__pycache__'), dirs_exist_ok=True)
manifest = {'revision':REV,'date':'2026-12-02','type':'MicroPython parent Pico application update',
    'status':'development output; not deployed; product calibration not verified',
    'payload_files':['src/calibration_write.py','src/calibration_guard.py'],
    'config_policy':'Keep deployed /src/config.py and settings. source_snapshot config contains repository defaults.',
    'files':entries}
(STAGE / 'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
runner = 'import sys,unittest; sys.path.insert(0,' + repr(str(STAGE / 'source_snapshot')) + '); sys.path.insert(1,' + repr(str(ROOT)) + '); import src; print("TESTED_SRC="+src.__file__,flush=True); suite=unittest.defaultTestLoader.discover(' + repr(str(ROOT / 'tests')) + '); result=unittest.TextTestRunner(verbosity=2).run(suite); sys.exit(not result.wasSuccessful())'
with (OUT / 'Package_Host_Mock_Tests_Rev0.log').open('w',encoding='utf-8') as log:
    result = subprocess.run([sys.executable,'-B','-c',runner],cwd=STAGE,stdout=log,stderr=subprocess.STDOUT,timeout=300)
if result.returncode:
    raise SystemExit('Package tests failed; see Package_Host_Mock_Tests_Rev0.log')
for e in entries:
    assert hashlib.sha256((STAGE / 'source_snapshot' / e['path']).read_bytes()).hexdigest() == e['sha256']
readme = '''AD mA/mV改版 Rev.0 / 2026-12-02
開発配布ID: NF55G_Pico_20261202_AD_milli_Rev0

ATEへのDMM取得・照会値は従来の倍率を維持します。
NF55G AD書込み時にだけA/Vの絶対値を1000倍し、mA/mVのfloat32 HEX8で送ります。
例: 0.8075 A -> 807.5 mA / 4449E000。
範囲設定calibration_limits.pyはA/Vのままです。

payload/src/の2ファイルが既存親Pico FWへの差分更新対象です。
配置前に試行・製品通信を停止して既存2ファイルを退避し、両方を更新してください。
個体設定/src/config.pyと校正・製造情報設定は保持します。
配置後は2ファイルのSHA-256照合・再起動・設定確認が必要です。
この配布物作成では実機配置・製品通信は行っていません。

source_snapshot/は再現確認用の親Picoソース一式です。
同梱src/config.pyはリポジトリの既定値で、校正・外部機器等はFalseです。
source_snapshot/を個体設定の上へ一括コピーしないでください。
USBサブMCUとMicroPython UF2ランタイムは変更対象外です。
manifest.jsonはsource_snapshot/全件のSHA-256を記録しています。
tests/は配布ソースで実行したHost/Mock回帰です。
実製品の校正精度・内部保存・AR読戻し・再投入保持・量産Timingは未確認です。
'''
(STAGE / 'README.txt').write_text(readme,encoding='utf-8')
for name in ('Implementation_Rev0.md','Package_Host_Mock_Tests_Rev0.log'):
    shutil.copyfile(OUT / name, STAGE / name)
zip_path = OUT / (REV + '.zip')
with zipfile.ZipFile(zip_path,'x',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(STAGE.rglob('*')):
        if p.is_file(): z.write(p,p.relative_to(STAGE).as_posix())
with zipfile.ZipFile(zip_path) as z:
    assert z.testzip() is None
    for e in entries:
        assert hashlib.sha256(z.read('source_snapshot/' + e['path'])).hexdigest() == e['sha256']
    for name in manifest['payload_files']:
        assert z.read('payload/' + name) == z.read('source_snapshot/' + name)
sha = hashlib.sha256(zip_path.read_bytes()).hexdigest()
(OUT / (REV + '.sha256')).write_text(sha+'  '+zip_path.name+'\n',encoding='ascii')
print(json.dumps({'zip':str(zip_path),'sha256':sha,'source_files':len(entries),'package_tests':'passed','zip_verified':True},indent=2))
