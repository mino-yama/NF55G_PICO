import json
from pathlib import Path
out=Path(__file__).resolve().parent
root=out.parents[3]
v=json.loads((out/'Verification_Rev2.json').read_text(encoding='utf8'))
a=json.loads((out/'Applied_Rev2.json').read_text(encoding='utf8'))
assert v['status']=='APPLIED_REBOOT_VERIFIED' and v['app_resumed'] and v['port_closed']
assert v['files']==a['expected_files'] and v['ram_ar_responses']==['0','1','42','1850']
count=len(v['files'])
(out/'Result_Rev2.txt').write_text('AR_READ 整形FW再書込み結果 2026-12-01 Rev.2\n\n'
 'ユーザー指示「修正FW書き込み」に基づき、親COM14へ実際に再書込みした。\n'
 '対象UID: 2d35a1e11ac125e3、対象ファイル: /src/calibration_write.py。\n'
 'AR選択点REF_RAWを十進整数単独へ変換する。0も有効。\n'
 '単位・ID・指数・小数点・OK・ADCを正常応答へ付加しない。\n'
 '比較・補完・書込み値への置換は行わず、ADC/REF原文はログに保持する。\n'
 'CAL_WRITEの詳細付き応答はユーザー指定により変更していない。\n\n'
 '既存動作を変更する追加コードはなく、承認済みRev.1とのバイト一致を確認。\n'
 '同一SHAの関連Host/Mock37件成功を再利用し、送信UART通し2試験も成功済み。\n'
 '現在試行があればTEST_ENDでログを閉じ、旧ファイルをPC・実機へ退避。\n'
 'stage compile・置換・読戻しSHA照合・親再起動を完了した。\n'
 '実機退避: /_ar_integer_before_confirm_20261201_rev2.py。\n'
 'PC退避: before_calibration_write.py、配置候補: payload/calibration_write.py、\n'
 '読戻し: readback_calibration_write.py。\n'
 '対象SHA-256: '+a['target_sha256']+'。\n\n'
 '再起動後の全'+str(count)+'件SHAが期待値と一致。非対象ファイル・個体設定を維持。\n'
 '実MicroPythonの独立RAM MockでAR_READ経路が0／1／42／1850を返すことを確認。\n'
 'これは製品UARTの実読戻し試験ではなく、製品AD/ARは自動送信していない。\n'
 'SD状態='+str(v['sd_status'])+'、ログ欠落='+str(v['log_drop_count'])+'。\n'
 '校正有効=True、号機限定照合=Falseを維持。\n'
 '通常アプリ常駐を再開しCOM14を閉じた。監視は停止指示を維持。\n'
 '製品通信・量産Timing等の残Issueは継続し、最新版／量産承認は記録しない。\n\n'
 '証跡: Applied_Rev2.json、Verification_Rev2.json、Validation_Provenance_Rev2.json、\n'
 'operations.jsonl、verify_operations.jsonl、各退避・payload・読戻しファイル。\n',encoding='utf8')
record={'status':'INSTALLED_VERIFIED_DEVELOPMENT','hardware_rewritten':True,
        'release_record_id':'NF55G_Pico_20261201_AR_Integer_Confirmed_Rev2',
        'uid':a['uid'],'port':'COM14','target':a['target'],'files':v['files'],
        'app_resumed':True,'port_closed':True,'monitor_restarted':False,'latest_approved':False}
(out/'Final_Status_Rev2.json').write_text(json.dumps(record,indent=2),encoding='utf8')
link='DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/AR_Integer_Confirmed_Deployment_Rev2/Result_Rev2.txt'
note='2026-12-01 ユーザー再書込み指示で、承認済みAR整数単独返却FWを親COM14へ実際に再配置。0有効・ADC/原文ログ保持、CAL_WRITE応答は変更なし。起動後全'+str(count)+'件SHA一致、RAM上AR経路0/1/42/1850確認、SD '+str(v['sd_status'])+'/drop'+str(v['log_drop_count'])+'、通常常駐復帰・ポート開放。[Rev.2配置結果]('+link+')。'
for name in ('CHANGELOG.md','ATE_Command_Master.md'):
 path=root/'docs'/name
 text=path.read_text(encoding='utf8')
 heading,body=text.split('\n',1)
 path.write_text(heading+'\n\n'+note+'\n'+body,encoding='utf8')
with (root/'docs/FW_Release_Version_Register_Rev0_20261111.md').open('a',encoding='utf8') as file:
 file.write('\n\n## 2026-12-01 AR整形FW再配置 Rev.2\n\n管理記録ID `NF55G_Pico_20261201_AR_Integer_Confirmed_Rev2`。親COM14 UID `2d35a1e11ac125e3`へ1ファイル再書込み・再起動、全'+str(count)+'件SHA一致。承認済み同一FWの関連37件・UART通し2件成功を参照。実RAM上AR経路の整数単独返却を確認、ポート開放。量産承認なし。[配置結果]('+link+')。\n')
print('REV2_WRITE_AND_BOOT_VERIFIED; PORT_RELEASED')
