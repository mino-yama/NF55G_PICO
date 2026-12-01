import json
from pathlib import Path
out=Path(__file__).resolve().parent
root=out.parents[3]
verified=json.loads((out/'Verification_Result_Rev0.json').read_text(encoding='utf8'))
assert verified['status']=='APPLIED_REBOOT_VERIFIED' and verified['app_resumed']
assert verified['serial_check_enabled'] is False and verified['calibration_enabled'] is True
assert len(verified['files'])==37
report='''校正号機照合 暫定OFF 配置結果 2026-12-01 Rev.0

ユーザー指定により000001限定の号機照合だけを暫定停止し、親COM14へ反映済み。
CALIBRATION_SAMPLE_SERIAL_CHECK_ENABLED=False。
校正機能本体CALIBRATION_SAMPLE_ENABLED=Trueは実機で維持。
S1.14B対応FW条件・有効INFO・6桁号機・現在試行・照会済みCache・範囲保護を維持。
Trueへ変更し再起動すると000001限定へ戻る。設定欠落時も従来の限定を維持する。

対象UID: 2d35a1e11ac125e3、COM14。
配置: /src/calibration_write.py、/src/config.pyの2件。
PC退避: backup/、実機退避: /_fw_before_serial_gate_off_20261201_rev0。
監視を正常停止後、実行中試行をTEST_ENDで終了してログを閉じてから配置。
2件compile・書込み・読戻し・再起動後、全37件SHA-256一致。
実機設定を含む配置payloadでHost/Mock全656件成功（23.388秒）。
実MicroPython上の独立RAM個体条件確認: S1.14B/000832=True、000001=True、
非対応FW=False、INFO欠落=False。製品へAD/AR/FUは送信せずに確認した。
BATT_CHG B上限0.9 A設定も維持。A点0.8070 Aは範囲外のまま。
SD_STATUS=OK、通常アプリ常駐を再開し、USB診断接続を終了。

今回、実製品への校正書込み・読戻しは自動実行していない。
ATEの次の明示コマンドから新設定が使われる。前試行の測定値は再起動後に引き継がない。
INFO_REFRESHと対象点の測定・照会を行う通常試行が必要。
製品PASS/FAILはATE、AR_READは読戻しのみでPico一致判定なし。
既存の製品通信timeout等の課題は継続し、最新版承認は記録していない。

証跡: Implementation_Rev0.txt、Candidate_Manifest_Rev0.json、applied.json、
Verification_Result_Rev0.json、Payload_Host_Mock_Test_Rev0.log、操作jsonl、payload/。
監視再開先はMonitor_Restart_Rev0.jsonに記録する。
'''
(out/'Result_Rev0.txt').write_text(report,encoding='utf8')
link='DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/Serial_Gate_Temporary_Off_Rev0/Result_Rev0.txt'
note='2026-12-01 暫定号機照合OFFを親COM14へ配置・再起動済み。実行中False・校正機能True、全37件SHA一致、実機設定込みHost/Mock656件成功。000832許可をRAM上で確認。実製品AD/ARは自動送信せず、FW・INFO・範囲保護は維持。 [配置結果]('+link+')。'
for name in ('CHANGELOG.md','ATE_Command_Master.md'):
 path=root/'docs'/name
 text=path.read_text(encoding='utf8')
 title,body=text.split('\n',1)
 path.write_text(title+'\n\n'+note+'\n'+body,encoding='utf8')
path=root/'docs/FW_Release_Version_Register_Rev0_20261111.md'
with path.open('a',encoding='utf8') as f:
 f.write('\n\n## 2026-12-01 校正号機照合の暫定OFF配置\n\n開発配置記録ID `NF55G_Pico_20261201_SerialGateOff_Rev0`。親UID `2d35a1e11ac125e3`へ2件配置、全37件SHA一致。正式版採番・最新版承認は行わず、暫定号機照合Falseとして記録。実機設定込み656件成功。実製品AD/ARは自動送信なし。[配置結果]('+link+')。\n')
print('DEPLOYMENT_RESULT_RECORDED')
