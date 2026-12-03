"""山田の確定指示と現行/配置記録の照合、関連試験、資料訂正。実機変更なし。"""
import hashlib,json,subprocess,sys
from pathlib import Path
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
verification=json.loads((ROOT/'docs/AD_Read_20261202_Rev0/Deployment_Rev0/Verification.json').read_text(encoding='utf-8'))
checks={}
for name in ('calibration_write.py','command_parser.py','main.py'):
 p=ROOT/'src'/name
 h=hashlib.sha256(p.read_bytes()).hexdigest()
 checks[name]={'local_sha256':h,'deployed_record_sha256':verification['hashes']['/src/'+name],
               'matches':h==verification['hashes']['/src/'+name]}
assert all(c['matches'] for c in checks.values())
with (BASE/'Confirmation_Tests.log').open('wb') as f:
 r=subprocess.run([sys.executable,'-B','-m','unittest','tests.test_ad_read_calc','tests.test_ar_calc_reference','tests.test_ad_calc_numeric_response','-v'],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
result={'policy_decider':'山田','instruction_correction_confirmed_by_user':True,
        'code_matches_deployment_record':checks,'test_returncode':r.returncode,
        'live_device_recheck':False,'firmware_changed':False,'product_commands_sent':False}
(BASE/'Confirmation_Result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
assert r.returncode==0
note='2026-12-02 方針決定者・山田の明示確認：先のAR=書込み/AD=計算値専用読出しという指示は、両コマンドの理解違いによる指示誤りとして訂正。製品AD=EEPROM書込み＋calc応答、AR=保存補正情報読出し、Pico AR_READ=実AR指定点REF、AD_READ=同一試行の直近正常AD応答calc保存値照会で確定。ATEは単位なし・丸めなし・小数点付き10進数/CRを維持。現行3ファイルは配置済み改版のSHAと一致、追加FW修正/配置なし。名称認識差は人間確認により解消、他の精度/形式/受入Issueは継続。[方針決定・指示訂正記録](AR_AD_Command_Clarification_20261202_Rev0/Decision_Rev1.md)。\n\n'
backup=BASE/'Before_Decision_Rev1';backup.mkdir(exist_ok=False)
for name in ('ATE_Command_Master.md','Data_Decode_Master.md','Cache_Master.md','Software_Module_Interface.md','Test_Specification.md','Open_Issues.md','CHANGELOG.md','FW_Release_Version_Register_Rev0_20261111.md'):
 p=ROOT/'docs'/name;b=p.read_bytes();(backup/name).write_bytes(b)
 text=b.decode('utf-8-sig')
 if name=='Open_Issues.md':
  text=text.replace('AR/AD名称対応の認識差（Open）','AR/AD名称対応の認識差（履歴：山田の指示訂正により名称対応確認済み。下記は訂正前の記録）',1)
 lines=text.splitlines(keepends=True)
 p.write_text(lines[0].rstrip()+'\n\n'+note+''.join(lines[1:]),encoding='utf-8')
print((BASE/'Confirmation_Tests.log').read_text(encoding='utf-8',errors='replace')[-500:])
print('Policy and correction recorded; deployed-code hashes match')
