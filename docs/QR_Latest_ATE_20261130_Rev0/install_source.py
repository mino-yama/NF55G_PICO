"""QR ID省略改良を原本退避後に適用し、正式リポジトリで全回帰を実行する。"""
import hashlib,json,shutil,subprocess,sys
from pathlib import Path
STAGE=Path(__file__).parent
REPO=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico')
OUT=REPO/'docs/QR_Latest_ATE_20261130_Rev0'
targets=['src/command_parser.py','src/qr_write_session.py','src/main.py']
assert not OUT.exists(),'Do not overwrite evidence'
OUT.mkdir();manifest=[]
for name in targets:
    old=(REPO/name).read_bytes();new=(STAGE/name).read_bytes()
    path=OUT/'backup_source'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(old)
    path=OUT/'payload'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(new)
    compile(new,name,'exec')
    manifest.append({'path':name,'before_sha256':hashlib.sha256(old).hexdigest(),'after_sha256':hashlib.sha256(new).hexdigest()})
(OUT/'source_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
for item in manifest:
    assert hashlib.sha256((REPO/item['path']).read_bytes()).hexdigest()==item['before_sha256']
    (REPO/item['path']).write_bytes((STAGE/item['path']).read_bytes())
shutil.copyfile(STAGE/'tests/test_qr_latest_ate.py',REPO/'tests/test_qr_latest_ate.py')
shutil.copyfile(STAGE/'Specification.md',OUT/'Specification.md')
shutil.copyfile(STAGE/'install_source.py',OUT/'install_source.py')
# テストのCコンパイラ・PIO資料などは正式リポジトリ相対にあるため、ここで全回帰する。
p=subprocess.run([sys.executable,'-B','-m','unittest','discover','-s','tests','-v'],cwd=REPO,capture_output=True)
log=(p.stdout+p.stderr).decode('utf-8','replace')
(OUT/'Host_Mock_Tests.log').write_text(log,encoding='utf-8')
print(log[-2000:],flush=True)
assert p.returncode==0,'Host/Mock regression failed; do not deploy'
head='\n\n## 2026-11-30 QRのID省略・直前情報方式\n\n'
body='ユーザー指示によりQR_GET?／QR_DATA?／QR_WRITEはIDなしで現試行・直前QR_SCANの取得を処理する。ATEは取得IDの抽出・照合・返送不要。新形式の応答はOK:QR_GET:<原文>／OK:QR_DATA:<100桁HEX>／OK:QR_WRITE。既存ID付き形式は互換用に維持。QR_DATA?照会済み、取消/期限切れ/終了の失効、実行後消費、内部HOST遅着排除を維持。親Pico2台への反映を準備する。\n\n[改良仕様・固定指令手順](QR_Latest_ATE_20261130_Rev0/Specification.md)、[全Host/Mockログ](QR_Latest_ATE_20261130_Rev0/Host_Mock_Tests.log)。\n'
for name in ('ATE_Command_Master.md','Software_Module_Interface.md','Test_Specification.md','CHANGELOG.md'):
    with (REPO/'docs'/name).open('a',encoding='utf-8') as stream:stream.write(head+body)
with (REPO/'docs/Open_Issues.md').open('a',encoding='utf-8') as stream:
    stream.write(head+'OI-23のATE取得ID返送要件はユーザー指示により省略形式を追加。通常ATEはIDを照合せず直前情報で処理する。内部HOST受付の遅着排除と試行/取得失効を保持。正式受入・起動/長時間条件等の既存残件は独断Closeしない。[仕様と検証](QR_Latest_ATE_20261130_Rev0/Specification.md)。\n')
print('SOURCE_INSTALLED_AND_HOST_MOCK_PASSED; hardware deployment pending',flush=True)
