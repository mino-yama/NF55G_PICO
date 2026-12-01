import json
from pathlib import Path
out=Path(__file__).resolve().parent
root=out.parents[3]
v=json.loads((out/'Deployment_Verification_Rev0.json').read_text(encoding='utf8'))
m=json.loads((out/'Candidate_Manifest_Rev0.json').read_text(encoding='utf8'))
assert v['status']=='APPLIED_REBOOT_VERIFIED' and v['app_resumed']
assert v['files']==m['candidate'] and len(v['files'])==37
assert v['sd_status']=='OK' and v['log_drop_count']==0
record={'release_record_id':'NF55G_Pico_20261201_IntegerReadback_Rev0',
        'status':'INSTALLED_VERIFIED_DEVELOPMENT','hardware_applied':True,
        'latest_approved':False,'uid':m['uid'],'port':'COM14','targets':m['targets'],
        'files':v['files'],'source_tests':672,'payload_tests':62,
        'product_ad_ar_sent':False,'pending_manufacturing_change_included':False}
(out/'Final_Deployment_Status_Rev0.json').write_text(json.dumps(record,indent=2),encoding='utf8')
(out/'Deployment_Result_Rev0.txt').write_text('整数返却プログラム 書込み結果 2026-12-01 Rev.0\n\n'
 '親Pico COM14／UID 2d35a1e11ac125e3へ、整数返却2ファイルを配置・読戻し・再起動済み。\n'
 '配置対象: /src/calibration_write.py、/src/nf55_decode.py。\n'
 '管理記録ID: NF55G_Pico_20261201_IntegerReadback_Rev0（FW内版数埋込みではない）。\n'
 '書込み前37件SHA照合・全37件PC退避、実機上の対象2件退避を完了。\n'
 '実機退避先 /_fw_before_integer_readback_20261201_rev0。PC退避 backup/。\n'
 '既存試行T001540を終了し、ログfile閉・queue空・SD OK/drop0確認後に書込み。\n'
 '初回の退避後状態取得でカウンタ名を誤り停止したが、正式なdrop_countへ直して再確認。\n'
 'その時点ではFW配置前で、再確認後に2件compile・配置・読戻しを実行した。\n\n'
 '起動後確認\n'
 '全37件SHA-256が候補manifestと一致。通常アプリ常駐へ復帰済み。\n'
 '実MicroPython上の独立RAMデータでIOUT12=1850、CHG_CURR=500、BATT_CURR=65535を確認。\n'
 'AR整数整形の結果0／1／1850／65535／4294967295を確認。小数点・単位・ID・OKなし。\n'
 'このRAM検証では製品UARTへAD/AR/D0を送信せず、外部ATE通信結果とは区別する。\n'
 '校正有効True、6桁全域受付の号機照合False、BATT_CHG B上限0.9 Aを維持。\n'
 'SD OK、ログ欠落0、HOST/QR初期化エラーなし。\n'
 '全ソースHost/Mock672件成功、実機設定込み配置候補関連62件成功。\n\n'
 '監視と残事項\n'
 '従前のCOM14監視はUSBエラーで終了していたことを発見。新ログへ受信専用監視を再開する。\n'
 '監視の再開状態・保存先はCOM14_Monitor_After_Integer_Rev0/status.json／launch.json。\n'
 '新試行の実ATE受信・製品AR通し・量産Timingは未検証。既存NF55通信timeout課題も継続。\n'
 '最新版承認・量産承認は記録しない。\n'
 '別案件ADU/BBUの新パラメータ・QR変更は今回の配置対象に含めていない。\n\n'
 '証跡\n'
 'Predeployment_Rev0.json、applied.json、Deployment_Verification_Rev0.json、\n'
 'Final_Deployment_Status_Rev0.json、各operations.jsonl、backup/、payload/、readback/。\n'
 '試験ログHost_Mock_Test_Rev0.log、Payload_Focused_Test_Rev0.log。\n',encoding='utf8')
link='DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/Integer_Readback_Rev0/Deployment_Result_Rev0.txt'
note='2026-12-01 整数返却を親COM14へ2件配置・再起動済み。全37件SHA一致、実機RAMでmA電流1850/500/65535とAR整数整形を確認。校正有効・号機照合OFF・B点上限0.9 Aを維持。全672件／実機設定込み関連62件成功。SD OK/drop0、製品AD/ARは自動送信なし。[配置結果]('+link+')。'
for name in ('CHANGELOG.md','ATE_Command_Master.md'):
 path=root/'docs'/name
 text=path.read_text(encoding='utf8')
 title,body=text.split('\n',1)
 path.write_text(title+'\n\n'+note+'\n'+body,encoding='utf8')
with (root/'docs/FW_Release_Version_Register_Rev0_20261111.md').open('a',encoding='utf8') as f:
 f.write('\n\n## 2026-12-01 整数返却2件の配置\n\n管理記録ID `NF55G_Pico_20261201_IntegerReadback_Rev0`。親UID `2d35a1e11ac125e3`（COM14）へcalibration_write.py／nf55_decode.pyを配置。全37件SHA一致、全672件／実機設定込み関連62件成功。SD OK/drop0、通常常駐復帰。実ATE通し・既存製品通信課題は継続し、最新版・量産承認なし。ADU/BBU別案件変更は未配置。[配置結果]('+link+')。\n')
print('DEPLOYMENT_RECORD_COMPLETE')
