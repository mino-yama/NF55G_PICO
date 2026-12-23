"""Repair the deployed Pico config without rewriting the verified package."""
import hashlib
import json
import time
from pathlib import Path
from mpremote.transport_serial import SerialTransport

OUT = Path(__file__).resolve().parent
PORT = "COM6"
UID = "69f7d45962cfdfad"
STAGE = "/_fixture_fw_repair_stage_20261207"
BACKUP = "/_fixture_fw_repair_backup_20261207"
HEADER = """import os,sys,machine,binascii,hashlib,json,gc
assert binascii.hexlify(machine.unique_id()).decode()=='69f7d45962cfdfad'
def digest(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  while True:
   b=f.read(512)
   if not b:break
   h.update(b)
 return binascii.hexlify(h.digest()).decode()
def exists(path):
 try:os.stat(path);return True
 except OSError as exc:
  if exc.args[0]==2:return False
  raise
"""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def record(label, code, stdout=b"", stderr=b""):
    entry = {"label": label, "code": code, "stdout": stdout.decode("utf-8", "replace"),
             "stderr": stderr.decode("utf-8", "replace")}
    with (OUT / "repair_operations.jsonl").open("a", encoding="utf-8") as log:
        log.write(json.dumps(entry, ensure_ascii=False) + "\n")
    if stderr:
        raise RuntimeError(label + ": " + entry["stderr"])
    return entry["stdout"].strip()


def connect():
    remote = SerialTransport(PORT, timeout=1)
    remote.enter_raw_repl(soft_reset=False)
    output, error = remote.exec_raw(HEADER + "print('TARGET_VERIFIED')", timeout=3)
    record("identity", HEADER, output, error)
    return remote


def main():
    config_path = OUT / "payload" / "src" / "config.py"
    config_data = config_path.read_bytes()
    expected_config = sha(config_data)
    compile(config_data, "/src/config.py", "exec")
    manifest = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    expected = {item["target"]: item["sha256"] for item in manifest["files"]}
    assert expected["/src/config.py"] == expected_config
    with (OUT / "result.json").open("r", encoding="utf-8") as source:
        state = json.load(source)

    remote = connect()
    try:
        code = HEADER + "assert not exists(" + repr(STAGE) + ") and not exists(" + repr(BACKUP) + ")\n"
        code += "os.mkdir(" + repr(STAGE) + ")\nos.mkdir(" + repr(BACKUP) + ")\nprint('REPAIR_DIRS_READY')"
        record("create repair directories", code, *remote.exec_raw(code, timeout=5))
        remote.fs_writefile(STAGE + "/config.py", config_data)
        code = HEADER + "assert digest(" + repr(STAGE + "/config.py") + ")==" + repr(expected_config) + "\n"
        code += "compile(open(" + repr(STAGE + "/config.py") + ",'rb').read(),'/src/config.py','exec')\n"
        code += "old=digest('/src/config.py')\nos.rename('/src/config.py'," + repr(BACKUP + "/config.py") + ")\n"
        code += "os.rename(" + repr(STAGE + "/config.py") + ",'/src/config.py')\n"
        code += "assert digest('/src/config.py')==" + repr(expected_config) + "\nprint('CONFIG_REPAIRED')"
        record("replace config atomically", code, *remote.exec_raw(code, timeout=6))
        remote.exec_raw_no_follow("import machine;machine.reset()")
        state["config_repair_reset_submitted"] = True
        (OUT / "result.json").write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    finally:
        remote.close()

    time.sleep(6)
    remote = connect()
    try:
        code = HEADER + "expected=" + repr(expected) + "\n"
        code += "for path,value in expected.items():assert digest(path)==value\n"
        code += "import src.config as cfg,calibration_limits as limits\n"
        code += "assert cfg.ATE_RESPONSE_TERMINATOR=='CR' and cfg.REPL_LOG_ENABLED is True\n"
        code += "assert cfg.EXTERNAL_INSTRUMENT_ENABLED is True and cfg.EXTERNAL_HOST_CHIPID=='73AD3A60D10514E9'\n"
        code += "assert cfg.QR_HOST_ENABLED is True and cfg.QR_HOST_ARM_ENABLED is True and cfg.CALIBRATION_SAMPLE_ENABLED is True\n"
        code += "assert limits.SETTINGS_REV=='20261203-Rev0' and limits.DISCHG_I_B_UPPER==0.50 and limits.BATT_CHG_B_UPPER==0.9\n"
        code += "a=getattr(sys.modules.get('src.main'),'active_app',None)\n"
        code += "assert a is not None and not a.logger.test_running and not a.logger.active and not a._comm_busy()\n"
        code += "assert a.protocol.last_result is None\nchecks={}\n"
        code += "for cmd in ('*IDN?','COMM_STATUS?','PICO_SELF_CHECK?','RTC_CHECK?','SD_STATUS?','LOG_DROP_COUNT?','FW_UPDATE'):\n checks[cmd]=a.execute_ate_line(cmd)\n"
        code += "assert checks['*IDN?']=='NF55G_PICO_FIXTURE,Rev.0'\n"
        code += "assert checks['COMM_STATUS?']=='OK:state=IDLE' and checks['FW_UPDATE']=='ERR:FU_DISABLED'\n"
        code += "manufacturing='PRESENT' if exists('/manufacturing_parameters.py') else 'MISSING_FAIL_CLOSED'\n"
        code += "print(json.dumps({'uid':binascii.hexlify(machine.unique_id()).decode(),'version':sys.version,'hashes_verified':len(expected),'settings':{k:getattr(cfg,k,None) for k in " + repr(("ATE_RESPONSE_TERMINATOR", "REPL_LOG_ENABLED", "EXTERNAL_INSTRUMENT_ENABLED", "EXTERNAL_HOST_CHIPID", "QR_HOST_ENABLED", "QR_HOST_ARM_ENABLED", "CALIBRATION_SAMPLE_ENABLED")) + "},'limits_revision':limits.SETTINGS_REV,'checks':checks,'manufacturing_parameters':manufacturing,'sd_files_modified':False,'nf55g_transaction':a.protocol.last_result is not None}))"
        try:
            output, error = remote.exec_raw(code, timeout=10)
            result = json.loads(record("post-repair verification", code, output, error))
        finally:
            remote.exec_raw_no_follow("import sys\nm=sys.modules.get('src.main')\na=getattr(m,'active_app',None) if m else None\nif a is not None:a.run()")
        (OUT / "runtime_verification.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        state.update(status="UPDATED_HASH_COMPILE_BOOT_VERIFIED_APP_RESUMED", runtime_verification=result,
                     config_repair_backup=BACKUP + "/config.py")
        (OUT / "result.json").write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({"status": state["status"], "uid": UID, "checks": result["checks"],
                          "hashes_verified": result["hashes_verified"]}, ensure_ascii=False, indent=2))
    finally:
        remote.close()


if __name__ == "__main__":
    main()
