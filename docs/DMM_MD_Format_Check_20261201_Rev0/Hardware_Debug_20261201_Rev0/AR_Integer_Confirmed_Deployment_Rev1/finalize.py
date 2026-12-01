import json
from pathlib import Path
out=Path(__file__).resolve().parent
root=out.parents[3]
v=json.loads((out/'Verification_Rev1.json').read_text(encoding='utf8'))
a=json.loads((out/'Applied_Rev1.json').read_text(encoding='utf8'))
assert v['status']=='APPLIED_REBOOT_VERIFIED' and v['app_resumed'] and v['port_closed']
assert v['files']==a['expected_files']
assert v['ram_ar_responses']==['0','1','42','1850']
count=len(v['files'])
record={'release_record_id':'NF55G_Pico_20261201_AR_Integer_Confirmed_Rev1',
        'status':'INSTALLED_VERIFIED_DEVELOPMENT','hardware_applied':True,
        'hardware_rewritten':True,'uid':a['uid'],'port':'COM14','files':v['files'],
        'targets':[a['target']],'latest_approved':False,'product_ad_ar_sent':False,
        'monitor_restarted':False,'port_closed':True}
(out/'Final_Status_Rev1.json').write_text(json.dumps(record,indent=2),encoding='utf8')
(out/'Result_Rev1.txt').write_text('AR整数単独返却 確定反映・書込み結果 2026-12-01 Rev.1\n\n'
 '承認内容: AR校正読戻しのREFを十進整数のみでATEへ返す。0も有効。\n'
 '単位・指数・小数点・ID・OK・ADCを付加せず、比較・補完を行わない。\n'
 '既存実装と同じ動作を維持し、0有効の確定をソースコメントへ明記した。\n\n'
 '書込み\n'
 '初回COM14アクセス拒否後、ユーザーの開放連絡を受けて再接続。\n'
 '親UID 2d35a1e11ac125e3へ/src/calibration_write.pyを実際に再配置した。\n'
 '現在試行があればTEST_ENDでログを閉じ、queue空・通信待機を確認してから更新。\n'
 '旧ファイルをPCと実機へ退避し、ステージcompile・置換・読戻し・親再起動を完了。\n'
 '実機退避: /_ar_integer_before_confirm_20261201_rev1.py。\n'
 'PC退避: before_calibration_write.py、候補: payload/calibration_write.py、\n'
 '読戻し: readback_calibration_write.py。\n'
 '対象SHA-256: '+a['target_sha256']+'。\n\n'
 '確認結果\n'
 '関連Host/Mock37件成功（2.619秒）。\n'
 '起動後の全'+str(count)+'件SHAが今回の配置期待値と一致し、非対象ファイルは保持。\n'
 '実MicroPythonの独立RAM MockでAR_READの選択点REFを0／1／42／1850と返すことを確認。\n'
 'この確認は実製品の校正値を変更・取得するものではなく、製品AD/ARは送信していない。\n'
 'SD状態='+str(v['sd_status'])+'、ログ欠落='+str(v['log_drop_count'])+'。\n'
 '校正有効=True、号機限定照合=Falseを維持。\n'
 'アプリ通常常駐へ復帰しCOM14を閉じた。監視は停止したまま。\n\n'
 '残事項\n'
 '実製品での今回再配置後AR通信・量産Timing・既存NF55通信課題は本作業の検証外。\n'
 '返却仕様の承認と、最新版／量産承認を区別し、後者は記録しない。\n'
 '詳細Requirement_Rev1.txt、Applied_Rev1.json、Verification_Rev1.json、\n'
 'Final_Status_Rev1.json、各operations.jsonl、Host_Mock_Test_Rev1.logを参照。\n',encoding='utf8')
link='DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/AR_Integer_Confirmed_Deployment_Rev1/Result_Rev1.txt'
note='2026-12-01 ユーザー承認「ARのREF読戻しを整数単独で返す、0も有効」を確定反映。親COM14へcalibration_write.pyを実際に再配置・読戻し・再起動し、全'+str(count)+'件SHA一致とRAM上のAR返却0/1/42/1850を確認。関連37件成功。製品AD/AR送信なし、監視停止維持・ポート開放。[配置結果]('+link+')。'
for name in ('ATE_Command_Master.md','CHANGELOG.md'):
 path=root/'docs'/name
 text=path.read_text(encoding='utf8')
 title,body=text.split('\n',1)
 path.write_text(title+'\n\n'+note+'\n'+body,encoding='utf8')
with (root/'docs/FW_Release_Version_Register_Rev0_20261111.md').open('a',encoding='utf8') as f:
 f.write('\n\n## 2026-12-01 AR整数単独返却の確定再配置\n\n管理記録ID `NF55G_Pico_20261201_AR_Integer_Confirmed_Rev1`。親UID `2d35a1e11ac125e3`、COM14、1ファイル再配置・起動後全'+str(count)+'件SHA一致。0有効の整数REF返却をRAM Mockで確認、関連37件成功。監視停止・ポート開放。量産承認なし。[配置結果]('+link+')。\n')
print('AR_INTEGER_DEPLOYMENT_RECORDED; PORT_RELEASED')
