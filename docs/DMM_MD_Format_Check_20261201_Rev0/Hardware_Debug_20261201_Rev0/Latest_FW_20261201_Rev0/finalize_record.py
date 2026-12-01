"""書込み・検証証跡を固定する。実機へのアクセスは行わない。"""
import hashlib
import json
from pathlib import Path
import zipfile

here = Path(__file__).resolve().parent
root = here.parents[3]
load = lambda name: json.loads((here / name).read_text(encoding="utf-8"))
manifest = load("Candidate_Manifest_Rev0.json")
boot = load("Boot_Verification_Rev0.json")
debug = load("Hardware_Debug_Result_Rev0.json")
applied = load("applied.json")
assert debug["status"] == "DEBUG_ISSUES" and debug["app_resumed"]
assert debug["actual_product_commands"] == ["D5"]
assert not debug["product_calibration_written"]
assert boot["hashes"] == manifest["candidate"]
for target, expected in manifest["candidate"].items():
    assert hashlib.sha256((here / "payload" / target.lstrip("/")).read_bytes()).hexdigest() == expected
for target, expected in applied["hashes"].items():
    assert manifest["candidate"][target] == expected

report = """2026-12-01 本日修正分の親Pico書込み・限定実機検証 Rev.0

結論
本日修正分をCOM14親Picoへ書込み済み。全37ファイルの起動後SHA-256照合一致。
管理用記録ID: NF55G_Pico_20261201_Rev1（開発候補。FW応答への版数埋込みではない）。
INFO_REFRESHでERR:ACK_TIMEOUTが再現したため、『問題なし／最新版確定』は保留。
アプリを通常常駐へ戻し、PC側COM14接続を終了。監視は開始していない。

変更内容・配置
対象UID: 2d35a1e11ac125e3、COM14、MicroPython 1.28 Pico 2。
配置対象: src/main.py、external_instrument_link.py、calibration_acquisition.py、
calibration_write.py、config.py（計5ファイル、配置先はCandidate_Manifest参照）。
すでに同一内容だった絶対値処理も含めて一式照合した。
CAL_MEASURE取得完了／CAL_MEASUREMENT照会: 絶対値・指数なし・単位なし・IDなしの小数点付き数値。
内部の符号付きDMM原文と詳細ログは保持する。
校正書込み: 絶対値にしてから既存範囲保護とfloat32化。AR_READは読戻しのみ、判定はATE。
HOST fault後の次の明示要求で一度だけ復旧。旧要求の再送はしない。
実機設定（校正・外部機器・QR有効）を保持し、EXTERNAL_AUTO_RECOVERY=Trueを明示。
汎用configの校正診断既定False、実機診断対象S1.14B/000001限定、FU禁止は維持。
PC退避backup/37件、実機退避/_fw_before_latest_20261201_rev1_a2。
初回は旧アプリのRAM上でmainのcompileがMemoryErrorとなり配置置換前に中止。
新しいraw REPL RAMで再実行し、5件compile・配置・読戻し・通常再起動を完了した。

確認できた事実
・実機configを含む配置payloadでHost Unit Test / Mock NF55G Test 全648件成功（13.856秒）。
・起動後37件SHA一致、ATE/NF UART生成、SD OK、外部機器/QR初期化エラーなし。
・実機試行T001534: 負のDMM原文-000.0009E-03（V）をmVへ換算した内部値
  -000.0009E+00に対し、CAL_MEASURE_BATT_CHG A 10000 MD?と
  CAL_MEASUREMENT_BATT_CHG? Aの正常応答はともに0.0009。
・親リンクfaultを意図的に立てた後、次のEXT_QUERY 10000 R?でHOST復旧。
  RECOVERY START/RESET_WAIT/READYを記録し、HOST nonceが変化、R3応答を取得。
  自然発生faultの原因解決や全条件の耐久合格を意味しない。
・実MicroPython上の独立RAM模擬で-1.85からAD本文413FECCCCD（+1.85）を生成。
  AR REF 00000000/00000001/00000002の全てをそのまま返し、一致判定なし。
  ここでのAD/ARは模擬プロトコルだけであり、製品へは送信していない。
・書込み直前パラメータ照合は別途Report_Rev0.txtに記録済み（独立144条件、関連29試験）。
  BATT_CHG Aは1.48～2.22 Aを維持。0.8086 Aを範囲外として拒否する。
  calibration_limits.pyの実機SHAは340bb0d3090032b64826aedf21cef2b9a7747b501a4bdc75f281a09ed665442b。
・接続製品S1.14B/000832は先行試行で確認済み。今回最終試行はD5失敗でINFO無効。
  AR_READ_BATT_CHG AはERR:CAL_SAMPLE_IDENTITYで拒否。診断個体制限は変更していない。
・最終試行の実製品コマンドはD5のみ（リトライあり）。実製品AD/AR/FU送信なし。
・TEST_END OK、PICO_SELF_CHECK全項目OK、SD_STATUS OK、LOG_DROP_COUNT 0、COMM IDLE。
  SD原本20261201_142616_T001534.csvをReal_SD_Debug_Log.csvへ回収。

未解決の事実
INFO_REFRESHはD5を2回送信（Command Retry=1）、411msでERR:ACK_TIMEOUT、ambiguous=True。
最終SD記録には対応するNF55 RX記録なし。ATEの応答待ちtimeoutとは異なる。
この記録だけから配線、製品状態、製品FW、受信同期のどれが原因かは断定しない。
ユーザー指定の個体制限を維持し、実製品校正書込み／読戻し試験は対象外とした。

未確認事項・最新版の扱い
・実ATE UART線を通したATEプログラムの受信・判定は未検証。
  実機の共通コマンド処理をUSB診断から呼び出し、ATE UARTサーバを一時退避して検証した。
・許可個体000001への実AD/AR通し、全回路・全範囲の精度、量産複合Timingは未確認。
・D5 ACK_TIMEOUTの原因特定・復旧を残す。通信仕様・Retry・個体制限を独断で変更しない。
・既存Open Issue（過去SD欠落、製品REF表現等）はCloseしない。
・書込み済み開発候補として保管し、最新版承認・量産承認は記録しない。

証跡
Candidate_Manifest_Rev0.json: 準備時点の候補（hardware_applied=Falseは当時の状態）。
applied.json: 書込み5件・読戻し・再起動指示。
Boot_Verification_Rev0.json: 起動後全37件照合。
Hardware_Debug_Result_Rev0.json: 最終実機試験。Attempt1～4は先行診断の履歴。
RAM_Calibration_Debug_Rev0.json / Real_DMM_Measurement_Rev0.json / Real_SD_Debug_Log.csv。
Payload_Host_Mock_Test_Rev0.log: 全648件結果。
Final_Status_Rev0.json: 現在の配置・検証・最新版保留状態。
前パラメータ監査: ../Prewrite_Parameter_Check_Rev0/Report_Rev0.txt。
配布一式ZIPはpayload以下の37件とmanifest・検証記録・本報告を含む。
設定はこの親Pico個体用。他個体へそのまま配置するための汎用設定ではない。
"""
(here / "Result_Rev0.txt").write_text(report, encoding="utf-8")
status = {
    "release_id": manifest["release_id"], "classification": "development_candidate",
    "hardware_applied": True, "full_payload_hashes_matched": len(boot["hashes"]),
    "latest_approved": False, "status": "INSTALLED_LATEST_PENDING_NF55_ACK_TIMEOUT",
    "host_mock_tests": 648, "hardware_trial": debug["trial_id"],
    "diagnostic_gate": "S1.14B / 000001 only; unchanged by user instruction",
    "real_product_calibration_written": False, "real_product_ar_read_tested": False,
    "physical_ate_wire_tested": False, "app_resumed": debug["app_resumed"],
    "issues": debug["errors"], "files": manifest["candidate"],
}
(here / "Final_Status_Rev0.json").write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")

relative = "DMM_MD_Format_Check_20261201_Rev0/Hardware_Debug_20261201_Rev0/Latest_FW_20261201_Rev0/Result_Rev0.txt"
note = ("2026-12-01 本日修正分を親COM14へ一式書込み、起動後37ファイルSHA一致、実機設定込みHost/Mock648件成功。"
        "実DMMの負値から取得・照会とも0.0009応答、明示要求によるHOST復旧、SD OK/drop0を確認。"
        "S1.14B/000001診断制限はユーザー指定で維持し、製品000832への実AD/ARは未実施。"
        "INFO_REFRESHのERR:ACK_TIMEOUTが残り、最新版確定は保留。 [書込み・限定検証結果](" + relative + ")。")
for name in ("CHANGELOG.md", "ATE_Command_Master.md"):
    path = root / "docs" / name
    content = path.read_text(encoding="utf-8")
    heading, rest = content.split("\n", 1)
    assert note not in content
    path.write_text(heading + "\n\n" + note + "\n" + rest, encoding="utf-8")
path = root / "docs/Open_Issues.md"
content = path.read_text(encoding="utf-8")
heading, rest = content.split("\n", 1)
issue = ("2026-12-01 NF55-D5-ACK-20261201（Open）：統合配置後T001534でINFO_REFRESHがD5送信2回・"
         "411ms・ERR:ACK_TIMEOUT（ambiguous=True）。当該SD記録にNF55 RXなし。ATEの待機timeoutとは扱わず、"
         "原因は未特定。実DMM数値応答・HOST復旧・SD確認は成功。個体制限維持のため実AD/AR未実施、"
         "最新版確定保留。 [限定検証結果](" + relative + ")。")
assert issue not in content
path.write_text(heading + "\n\n" + issue + "\n" + rest, encoding="utf-8")

register = root / "docs/FW_Release_Version_Register_Rev0_20261111.md"
with register.open("a", encoding="utf-8") as stream:
    stream.write("\n\n## 2026-12-01 開発候補の配置・限定検証追記\n\n"
                 "記録ID `NF55G_Pico_20261201_Rev1`。正式な版数方式の確定・FW応答への埋込みではない。"
                 "親UID `2d35a1e11ac125e3`（COM14）へ5件書込み、起動後37件SHA一致。"
                 "実機設定込みHost/Mock648件成功、DMM絶対値応答・HOST復旧・SD正常を確認。"
                 "D5 ACK_TIMEOUTが残るため最新版確定保留、量産承認なし。"
                 "診断個体S1.14B/000001制限維持、接続製品000832への実AD/AR未実施。\n\n"
                 "[書込み・検証報告](" + relative + ")、"
                 "[最終配置manifest](" + relative.replace("Result_Rev0.txt", "Final_Status_Rev0.json") + ")。\n")

archive = here / "NF55G_Pico_20261201_Rev1_CANDIDATE.zip"
assert not archive.exists()
evidence = ["Candidate_Manifest_Rev0.json", "Final_Status_Rev0.json", "applied.json",
            "Boot_Verification_Rev0.json", "Hardware_Debug_Result_Rev0.json", "Result_Rev0.txt",
            "RAM_Calibration_Debug_Rev0.json", "Real_DMM_Measurement_Rev0.json", "Real_SD_Debug_Log.csv",
            "Payload_Host_Mock_Test_Rev0.log"]
with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as output:
    for path in sorted((here / "payload").rglob("*.py")):
        output.write(path, path.relative_to(here).as_posix())
    for name in evidence:
        output.write(here / name, name)
with zipfile.ZipFile(archive) as check:
    assert check.testzip() is None
    for target, expected in manifest["candidate"].items():
        assert hashlib.sha256(check.read("payload" + target)).hexdigest() == expected
sha = hashlib.sha256(archive.read_bytes()).hexdigest()
(here / "Package_SHA256_Rev0.txt").write_text(sha + "  " + archive.name + "\n", encoding="ascii")
print(json.dumps({"status": status["status"], "payload_files": len(manifest["candidate"]),
                  "archive": archive.name, "zip_integrity": "OK", "sha256": sha}, indent=2))
