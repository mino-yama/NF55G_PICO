"""既存成果物を上書きせずAR実読出し改版の全回帰記録と配布物を作る。"""
import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
REV = 'NF55G_Pico_20261202_AR_NF_read_Rev0'
entry = ('2026-12-02 ユーザー指示：`AR_READ_<回路> <A/B>`を直近AD参考表示から実NF55G AR読出しへ変更。'
         '選択点の整数HEX REF8を丸めず単位なし小数点付き十進数（例1.0）で返す。'
         'ARにない小数桁の復元やAD calcによる代用は行わない。'
         '既存AR_NF_READ整数診断、試行/個体保護、ACK後T2=100msを維持。'
         '配布準備のみ・実機未配置。関連IssueはOpen継続。'
         '[仕様・検証](AR_NF_Read_20261202_Rev0/Implementation_Rev0.md)。\n\n')
for name in ('ATE_Command_Master.md','Data_Decode_Master.md','Software_Module_Interface.md',
             'Cache_Master.md','Test_Specification.md','Open_Issues.md','CHANGELOG.md',
             'FW_Release_Version_Register_Rev0_20261111.md'):
    p = ROOT / 'docs' / name
    before = p.read_bytes()
    backup = BASE / 'before' / name
    assert not backup.exists(), 'Already built: ' + str(backup)
    backup.write_bytes(before)
    text = before.decode('utf-8-sig')
    lines = text.splitlines(keepends=True)
    p.write_text(lines[0].rstrip()+'\n\n'+entry+''.join(lines[1:]), encoding='utf-8')

with (BASE / 'Regression.log').open('wb') as log:
    result = subprocess.run([sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
                            cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
(BASE / 'Regression_Result.json').write_text(json.dumps({'command':'python -B -m unittest discover -s tests -v',
    'returncode':result.returncode,'hardware_test':False,'pico_deployed':False}, indent=2), encoding='utf-8')
if result.returncode:
    print((BASE/'Regression.log').read_text(encoding='utf-8',errors='replace')[-8000:])
    raise SystemExit(result.returncode)

files = {'payload/src/calibration_write.py': ROOT/'src/calibration_write.py',
         'tests/test_ar_calc_reference.py': ROOT/'tests/test_ar_calc_reference.py',
         'Implementation_Rev0.md': BASE/'Implementation_Rev0.md',
         'Regression.log': BASE/'Regression.log', 'Regression_Result.json': BASE/'Regression_Result.json'}
for p in (ROOT/'src').glob('*.py'):
    files['source_snapshot/src/'+p.name] = p
manifest = {'release':REV,'pico_deployed':False,'payload':['src/calibration_write.py'],
            'files': {n:hashlib.sha256(p.read_bytes()).hexdigest() for n,p in files.items()}}
(BASE/'Manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
archive = BASE/(REV+'.zip')
with zipfile.ZipFile(archive, 'x', zipfile.ZIP_DEFLATED) as z:
    for name,p in files.items():
        z.write(p,name)
    z.write(BASE/'Manifest.json','Manifest.json')
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for name, digest in manifest['files'].items():
        assert hashlib.sha256(z.read(name)).hexdigest()==digest
(BASE/'Archive_SHA256.txt').write_text(hashlib.sha256(archive.read_bytes()).hexdigest()+'  '+archive.name+'\n',encoding='utf-8')
print((BASE/'Regression.log').read_text(encoding='utf-8',errors='replace')[-350:])
print(archive)
