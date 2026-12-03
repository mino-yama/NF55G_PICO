"""検証済みの配置結果を資料へ記録する。"""
import json
from pathlib import Path
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
OUT=BASE/'Deployment_Rev0'
v=json.loads((OUT/'Verification.json').read_text(encoding='utf-8'))
c=json.loads((OUT/'verify_Session_Closed.json').read_text(encoding='utf-8'))
assert v['status']=='REBOOT_HASH_AND_RAM_VERIFIED' and c['port_closed'] and c['app_resume_submitted']
text='''# AD_READ追加FW 配置結果 / 2026-12-02 Rev.0

親Pico COM14、UID 2d35a1e11ac125e3へNF55G_Pico_20261202_AD_read_Rev0を適用した。

## 適用と確認

変更前のPythonファイル53件をPCへ退避。配置対象は/src/calibration_write.py、/src/command_parser.py、/src/main.pyの3件。StageのSHA・MicroPython compileを確認し、変更前ファイルをPico上の/_ad_read_before_20261202_rev0へ退避して切替えた。3件の読戻しバイト一致、配置後および再起動後の全53件SHA一致を確認。個体configと他機能を保持。

Host/Mock全723件成功。再起動後、実MicroPython上の隔離Mockで全10点のAD_READ解析、保存値なしエラー、正確な小数806.06219482421875の数値単独/CR返却、NF55G送信ゼロとログ出典を確認した。これらの値はMock入力であり、製品実測値ではない。実アプリ共通入口でもAD_READ_BATT_CHG Bが受理され、現在の試行外状態に対応するERR:CAL_NO_ACTIVE_TRIALを返すことを確認。

通常アプリ再開を要求しTracebackなし、COM14解放済み。再起動後SD=OK/drop0、試行なし、通信idle、ATE待機なし、queue=0。

## 使用方法と制約

ATEからAD_READ_BATT_CHG Bなどを送ると、同一試行・同一製品・指定点の直近正常AD応答calc_valueを返す。NF55GへADを書込み直さない。現在値の再計算や再起動前の値の復元ではない。同一試行で正常AD応答が未取得ならERR:AD_CALC_UNAVAILABLE、試行外はERR:CAL_NO_ACTIVE_TRIAL。実AR読出しのAR_READは維持。

今回の配置と検証ではNF55G製品コマンドを送っておらず、校正値は変更していない。新規AD書込み成功後の実製品calc取得・実ATE線上受入は未確認。SD原因、小数内部保持、AR正式表現など既存Issueは継続。

証跡：Preparation.json、Applied.json、Verification.json、各Session_Closed.json、backup/、readback/、operations.jsonl。
'''
(OUT/'Deployment_Result_Rev0.md').write_text(text,encoding='utf-8')
note='2026-12-02 AD_READ追加版 NF55G_Pico_20261202_AD_read_Rev0 を親Pico COM14へ3件配置。変更前53件退避、配置後/再起動後全53件SHA一致、個体設定保持。Host/Mock723件成功、実MicroPython隔離Mockで全10点の小数/CR・無通信・欠落時エラーを確認。実アプリAD_READ受理確認（現在試行外）。製品コマンド送信なし、SD OK/drop0、通常アプリ再開・ポート解放。実製品成功AD後の値取得/ATE実線受入は未確認。[配置結果](AD_Read_20261202_Rev0/Deployment_Rev0/Deployment_Result_Rev0.md)。\n\n'
for name in ('ATE_Command_Master.md','Data_Decode_Master.md','Test_Specification.md','Open_Issues.md','CHANGELOG.md','FW_Release_Version_Register_Rev0_20261111.md'):
 p=ROOT/'docs'/name
 lines=p.read_text(encoding='utf-8').splitlines(keepends=True)
 p.write_text(lines[0].rstrip()+'\n\n'+note+''.join(lines[1:]),encoding='utf-8')
print(OUT/'Deployment_Result_Rev0.md')
