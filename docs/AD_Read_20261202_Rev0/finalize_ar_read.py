import json
from pathlib import Path
BASE=Path(__file__).resolve().parent/'AR_Read_All_20261202_185351'
initial=json.loads((BASE/'Result.json').read_text(encoding='utf-8'))
retry=json.loads((BASE/'Retry2_Result.json').read_text(encoding='utf-8'))
values=dict(initial['results']);values.update(retry['results'])
assert len(values)==10 and all(not v.startswith('ERR:') for v in values.values())
assert retry['TEST_END']=='OK' and not retry['state_after']['active'] and not retry['state_after']['busy']
record={'trial':'T001575','unit_serial':initial['identity']['UNIT_SERIAL'],'fw_rev':initial['identity']['FW_REV'],
        'results':values,'initial_errors':{k:v for k,v in initial['results'].items() if v.startswith('ERR:')},
        'retry_results':retry['results'],'state_after':retry['state_after'],'product_write_sent':False,
        'test_end':'OK','app_resume_submitted':retry['app_resume_submitted'],'port_closed':retry['port_closed'],
        'method':'Pico execute_ate_line; actual NF55G AR transactions; physical ATE wire reception not tested'}
(BASE/'Final_Result.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
lines=['# AR_READ 全ポイント最終結果','','2026-12-02。確認試行T001575、NF55G S1.14B、号機000832。',
       'PicoのATE共通処理入口を実行し、実NF55GのAR応答から得たATE返却文字列。実ATE線上受信試験とは区別する。','',
       '|回路|A点 ATE戻り値|B点 ATE戻り値|','|---|---:|---:|']
for target in ('DISCHG_I','BATT_V','ACDC12V_V','BATT_CHG','12VOUT_V'):
 lines.append('|'+target+'|'+values['AR_READ_'+target+' A']+'|'+values['AR_READ_'+target+' B']+'|')
lines += ['', '全10点の数値取得を確認。ARの整数HEX REFを単位なし小数点付き十進数として返す。.0は書式であり、小数精度を示さない。', '',
          '初回BATT_CHG AはERR:AR_READ_TIMEOUT、後続3点はERR:BUSY。通常schedulerで遅着データを処理し、300msの静穏を確認して残4点を別要求として再実行し成功。AR T2=100msと再送設定は変更していない。初回の異常を成功で上書きせずResult.json/T001575.csvへ保持。', '',
          '再確認の最初の保守スクリプトは時刻差API名の誤りで製品送信前に停止（Retry_Result.json）。SystemClockの単調累積時刻へ合わせて修正した後の実行結果はRetry2_Result.json。PicoのFW変更・リセットなし。', '',
          'TEST_END=OK。終了後SD=OK/drop0、試行停止、通信idle、アプリ再開要求・Tracebackなし・COM14解放済み。AD・校正書込みは送っていない。', '',
          '証跡：T001575.csv（PicoのSDから取得）、Result.json、Retry_Result.json、Retry2_Result.json、Final_Result.json、各Operations.jsonl。']
(BASE/'Final_Result.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print(BASE/'Final_Result.md')
