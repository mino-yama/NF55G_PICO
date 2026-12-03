import hashlib,json,subprocess,sys,zipfile
from pathlib import Path
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
REV='NF55G_Pico_20261202_AD_read_Rev0'
TARGETS=['src/calibration_write.py','src/command_parser.py','src/main.py']
note='2026-12-02 AD_READ_<回路> <A/B>を追加。同一試行/製品/点の直近正常AD応答calcを、丸めず単位なし小数文字列で返す。製品へのAD送信・再書込み・AR代用なし。保存値なしはERR:AD_CALC_UNAVAILABLE、試行外はERR:CAL_NO_ACTIVE_TRIAL。AR_READ実AR読出しは維持。関連IssueはOpen継続。[仕様](AD_Read_20261202_Rev0/Implementation_Rev0.md)。\n\n'
for name in ('ATE_Command_Master.md','Data_Decode_Master.md','Cache_Master.md','Software_Module_Interface.md','Test_Specification.md','Open_Issues.md','CHANGELOG.md','FW_Release_Version_Register_Rev0_20261111.md'):
 p=ROOT/'docs'/name
 b=p.read_bytes();dest=BASE/'before'/name
 assert not dest.exists()
 dest.write_bytes(b)
 lines=b.decode('utf-8-sig').splitlines(keepends=True)
 p.write_text(lines[0].rstrip()+'\n\n'+note+''.join(lines[1:]),encoding='utf-8')
with (BASE/'Regression.log').open('wb') as f:
 r=subprocess.run([sys.executable,'-B','-m','unittest','discover','-s','tests','-v'],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
print((BASE/'Regression.log').read_text(encoding='utf-8',errors='replace')[-2200:])
assert r.returncode==0
files={'payload/'+p:ROOT/p for p in TARGETS}
files.update({'source_snapshot/src/'+p.name:p for p in (ROOT/'src').glob('*.py')})
files.update({'tests/test_ad_read_calc.py':ROOT/'tests/test_ad_read_calc.py','Implementation_Rev0.md':BASE/'Implementation_Rev0.md','Regression.log':BASE/'Regression.log'})
manifest={'release':REV,'payload':TARGETS,'files':{n:hashlib.sha256(p.read_bytes()).hexdigest() for n,p in files.items()}}
(BASE/'Manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
archive=BASE/(REV+'.zip')
with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
 for n,p in files.items():z.write(p,n)
 z.write(BASE/'Manifest.json','Manifest.json')
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for n,h in manifest['files'].items():assert hashlib.sha256(z.read(n)).hexdigest()==h
(BASE/'Archive_SHA256.txt').write_text(hashlib.sha256(archive.read_bytes()).hexdigest()+'  '+archive.name+'\n',encoding='utf-8')
print(archive)
