import json,shutil
from pathlib import Path
root=Path('C:/Users/m_yamada/OneDrive/My Document/NF55G/NF55G_Pico')
case=root/'docs/QR_Latest_ATE_20261130_Rev0/Emergency_T001497_Rev0/DMM_Startup_RootCause_20261130_Rev0'
stage=Path(__file__).resolve().parent
names=['Cold_Start_R2_20261130_191529.json','Cold_Start_R3_20261130_191632.json','Cold_Start_R4_20261130_191752.json']
cycles=[]
for index,name in enumerate(names,1):
 data=json.loads((case/name).read_text(encoding='utf-8'))
 assert data['status']=='PASS' and data['port_released'] and not data['reset_sent'] and not data['product_commands_sent']
 assert data['last_host_info'].endswith(':READY') and ':BFCF2EDB84B0B37F:' in data['last_host_info']
 assert data['idn'].startswith('OK:EXT_RX:32:') and data['f']=='OK:EXT_RX:5:4630310D0A'
 old=data['baseline'].split(':')[-2];new=data['last_host_info'].split(':')[-2];assert old!=new
 e=data['events'];off=next(x['seconds'] for x in e if x['kind']=='PARENT_USB_DISAPPEARED');on=next(x['seconds'] for x in e if x['kind']=='PARENT_USB_RETURNED')
 assert on-off>=10
 query=next(x for x in e if x['kind']=='TX' and x['command'].startswith('EXT_QUERY'))
 replies=[x for x in e if x['kind']=='REPLY' and x['command'].startswith('EXT_QUERY') and x['reply'].startswith(('OK:EXT_RX:','ERR:EXT_'))]
 cycles.append({'physical_cycle':index,'file':name,'usb_absent_seconds':round(on-off,3),'initial_timeout_ms':data.get('initial_timeout_ms',2500),
  'initial_idn':data['initial_idn'],'initial_request_elapsed_seconds':round(replies[0]['seconds']-query['seconds'],3),
  'first_dmm_query_after_parent_usb_return_seconds':round(query['seconds']-on,3),'old_host_nonce':old,'new_host_nonce':new,'final_host_state':'READY','final_idn_verified':True,'f_reply':'F01','reset_count':0})
assert cycles[1]['initial_idn']=='ERR:EXT_LINK_NOT_READY:AMBIGUOUS=0'
assert cycles[2]['initial_idn'].startswith('OK:EXT_RX:32:')
summary={'status':'COUNTERMEASURE_DEPLOYED_COLD_POWER_3_CYCLES_VERIFIED','parent_uid':'2d35a1e11ac125e3','dmm_host_uid':'BFCF2EDB84B0B37F',
 'regression_tests':620,'cold_power_cycles':cycles,'production_startup_timeout_ms':10000,'normal_query_timeout_ms':2500,
 'host_firmware_changed':False,'host_reset_sent_during_tests':False,'product_commands_sent':False,'com7_released':True,
 'limits':['Only this parent/HOST combination tested','Original timeout-latch reproduced on native C/Python, not physically reproduced before update','Cold cycle 2 first 2500ms request returned definite LINK_NOT_READY then next explicit request recovered','Independent parent-only or HOST-only restart not accepted as automatic fault recovery']}
(case/'Cold_Power_Acceptance.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
table='\n'.join('| {} | {}秒 | {}ms | {} | {}秒 | READY / 7355 / F01 |'.format(c['physical_cycle'],c['usb_absent_seconds'],c['initial_timeout_ms'],'初回成功' if c['initial_idn'].startswith('OK:') else '未送信LINK_NOT_READY→次の明示要求で成功',c['initial_request_elapsed_seconds']) for c in cycles)
report='''# DMM電源投入時の接続対策・実機受入 Rev.1

2026-11-30。親2d35a1e11ac125e3（COM14）、DMM HOST BFCF2EDB84B0B37F、meter-host-relay-20261125.2、DMM ADC7355/246410099。

## 結果と運用条件

親の起動待ち対策を配置し、**全体電源OFF/10秒以上/通常ONを3回実施。3回とも追加リセットなしで最終HOST READY・DMM識別・F01成功**。起動時のUSB準備待ちを実機で観測したため、量産開始前の最初のDMM確認は `EXT_QUERY 10000 *IDN?`、その後の通常照会は `EXT_QUERY 2500 F?` とする。10秒はATE要求に明示する値で、FWが勝手に要求期限を延ばすものではない。

| 実施回 | 親USB切断時間 | 初回指定期限 | 起動直後の結果 | 初回要求の応答所要 | 最終結果 |
|---|---:|---:|---|---:|---|
'''+table+'''

切断時間はPCが親USBを検出できなかった区間。ユーザーから親・HOST・DMMの全体OFF、10秒待ち、通常ON実施の回答を各回得た。全回でHOST起動nonceの変化も確認。秒数はPC観測値で、装置の電源投入時刻そのものや機器単体起動所要時間ではない。

2回目は最初の2.5秒要求がERR:EXT_LINK_NOT_READY:AMBIGUOUS=0となった。これはUSB未準備でQを送っていない明示拒否で、故障や製品判定ではない。その後の明示照会で識別とF01が成功し、恒久FAULTを残さず復帰できた。追加HOST/親リセットは送っていない。3回目は初回要求の指定を10秒に変更して初回から成功。3回すべての初回2.5秒要求が成功した、とは報告しない。

## 対策内容

src/external_instrument_link.pyだけ変更。初回session未確立・機器Q未作成の間、識別Hだけ100ms間隔で再照会し、NOT_READY/BUSYを元のATE期限内で待つ。Q未送信の期限切れは親に新規FAULTを保持せず、次の明示要求で再照合できる。機器コマンドQは一度のみ。Q送信後の成否不明・HOST自身のFAULT・ID不一致・管理RST後の既存FAULT保持は維持する。

MicroPythonで未対応のstr.isalnumによる管理エラー処理の例外も、ASCII文字検査へ限定修正。ATEのID不要QR仕様やQR取得失敗時の書込み禁止は維持。HOST FWは変更していない。親のDMM有効設定・個体HOST ID・QR設定を含むconfig SHAは配置前後で完全一致。

## 根拠と限界

修正前の「初回H未応答でQ未送信でも親FAULT保持」はnative C HOST＋Pythonで再現し、修正後に回復を確認した。現物の変更前全体電源試験は未採取で、ユーザーが経験した毎回の不通原因がこの経路だけだったとは断定しない。現物では今回、起動直後のUSB準備不足と、対策版でリセットなし復帰できることを確認した。

この親/HOST組合せの全体電源投入3回が受入範囲。片側だけの再起動や別治具の動作を一括保証しない。HOSTがBOOTSELでUSB接続されていた事象は別途原記録を残した。BOOTSEL中は通常FWが動かないため、通常運用ではBOOTSELを押さずに起動する。

## 量産開始前の固定指令

ATEは親Picoが応答可能になってから、順番に要求・応答を完了させる。

```text
*IDN?
EXT_QUERY 10000 *IDN?
HOST_INFO? METER
EXT_QUERY 2500 F?
```

期待値：親識別NF55G_PICO_FIXTURE,Rev.0、DMM識別はOK:EXT_RXでADC Corp.,7355を含む原文、HOST状態READY、F?はOK:EXT_RX:5:4630310D0A。起動確認時のPC/ATE側受信待ちも10秒要求の完了を受けられる長さにする。成功確認後に通常試験へ進む。ERRのまま量産を開始せず、HOST FAULTや成否不明を無条件解除しない。

これは起動確認の指令列で、製品TEST_STARTや製品制御・校正・QR_WRITEは送っていない。量産プログラム全体の実行は今回の電源投入試験には含まれない。

## 原記録

- [全体集計・各回タイミング](Cold_Power_Acceptance.json)
- [1回目](Cold_Start_R2_20261130_191529.json)
- [2回目：2.5秒の未準備と復帰](Cold_Start_R3_20261130_191632.json)
- [3回目：初回10秒指定](Cold_Start_R4_20261130_191752.json)
- [実機配置・設定保持・起動](Deploy_2d35a1e11ac125e3_20261130_183747/result.json)
- [全620回帰試験](Full_Regression.log)
- [修正仕様](Specification.md)

全回終了後にCOM7を解放。親の常駐処理は継続中。実機とPCの原文、当該時点の試験スクリプトを保全。
'''
target=case/'Cold_Power_Acceptance_Rev1.md';assert not target.exists();target.write_text(report,encoding='utf-8')
status=json.loads((case/'Status.json').read_text(encoding='utf-8'))
status.update(status=summary['status'],cold_power_cycle_verified=True,cold_power_cycles_completed=3,production_startup_timeout_ms=10000,acceptance_record=target.name,com7_released=True)
(case/'Status.json').write_text(json.dumps(status,ensure_ascii=False,indent=2),encoding='utf-8')
(case/'Report.md').open('a',encoding='utf-8').write('\n\n## 2026-11-30 電源投入3回の実機確認完了\n\n全体OFF/ON3回でHOST新nonce・READY・DMM7355識別・F01成功。2回目の初回2500msではUSB未準備を観測し、FAULTを保持せず次の明示要求で復帰。3回目の初回10000msは初回成功。追加リセットなし、COM7解放。起動時の最初の確認は10000msとする。[受入結果 Rev.1](Cold_Power_Acceptance_Rev1.md)。\n')
shutil.copyfile(stage/'dmm_cold_start_capture.py',case/'dmm_cold_start_capture_accepted.py')
shutil.copyfile(Path(__file__),case/'record_cold_acceptance.py')
entry='\n\n## 2026-11-30 DMM起動待ち対策・全体電源投入3回確認\n\n親COM14/2d35a1e11ac125e3とHOST BFCF2EDB84B0B37Fで全体OFF/ON3回、各回新nonce/READY・7355識別・F01成功。2回目初回2500msは未送信LINK_NOT_READYを観測、追加リセットなしで次の明示要求が成功。3回目初回10000msで初回成功。量産開始時の初回DMM識別はEXT_QUERY 10000 *IDN?、通常照会2500ms。全620回帰成功。機器コマンドの再送や曖昧FAULT解除は追加なし。COM7解放。実機の変更前全体電源症状との単一原因の断定や、別治具/片側起動の保証はしない。[受入結果](QR_Latest_ATE_20261130_Rev0/Emergency_T001497_Rev0/DMM_Startup_RootCause_20261130_Rev0/Cold_Power_Acceptance_Rev1.md)。\n'
for name in ('Real_Hardware_Test_Log.md','Open_Issues.md','CHANGELOG.md','Test_Specification.md','ATE_Command_Master.md'):
 with (root/'docs'/name).open('a',encoding='utf-8') as f:f.write(entry)
print(json.dumps({'report':str(target),'cycles':cycles},ensure_ascii=False,indent=2))
