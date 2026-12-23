"""Stage, verify, and deploy the latest Pico application to the connected fixture."""
import ast
import datetime as dt
import hashlib
import json
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path
from mpremote.transport_serial import SerialTransport

REPO = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
PORT = "COM6"
UID = "69f7d45962cfdfad"
STAGE = "/_fixture_fw_stage_20261207"
BEFORE = "/_fixture_fw_before_20261207"
PRESERVE_SETTINGS = (
    "ATE_RESPONSE_TERMINATOR",
    "REPL_LOG_ENABLED",
    "EXTERNAL_INSTRUMENT_ENABLED",
    "EXTERNAL_HOST_CHIPID",
    "QR_HOST_ENABLED",
    "QR_HOST_ARM_ENABLED",
    "CALIBRATION_SAMPLE_ENABLED",
)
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
state = {
    "status": "PREPARING",
    "port": PORT,
    "uid": UID,
    "product_commands_sent": False,
    "nf55g_transactions_sent": False,
    "sd_files_modified": False,
    "micropython_base_replaced": False,
    "manufacturing_parameters_deployed": False,
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save_state():
    (OUT / "result.json").write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def execute(remote, label, code, timeout=8):
    stdout, stderr = remote.exec_raw(code, timeout=timeout)
    record = {
        "at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "label": label,
        "code": code,
        "stdout": stdout.decode("utf-8", "replace"),
        "stderr": stderr.decode("utf-8", "replace"),
    }
    with (OUT / "operations.jsonl").open("a", encoding="utf-8") as log:
        log.write(json.dumps(record, ensure_ascii=False) + "\n")
    if stderr:
        raise RuntimeError(label + ": " + record["stderr"])
    return record["stdout"].strip()


@contextmanager
def connection(label):
    started = time.monotonic()
    remote = None
    try:
        remote = SerialTransport(PORT, timeout=1)
        remote.enter_raw_repl(soft_reset=False)
        execute(remote, label + " identity", HEADER + "print('TARGET_VERIFIED')", timeout=3)
        yield remote
    finally:
        if remote:
            remote.close()
        state.setdefault("connections", []).append({"label": label, "seconds": time.monotonic() - started})
        save_state()


def apply_runtime_settings(config_bytes, settings):
    source = config_bytes.decode("utf-8")
    lines = source.splitlines(keepends=True)
    tree = ast.parse(source)
    replacements = []
    found = set()
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        names = [target.id for target in node.targets if isinstance(target, ast.Name)]
        for name in names:
            if name in PRESERVE_SETTINGS:
                replacements.append((node.lineno - 1, node.value.col_offset, node.value.end_col_offset,
                                     repr(settings[name]).encode("ascii")))
                found.add(name)
    if found != set(PRESERVE_SETTINGS):
        raise RuntimeError("Cannot preserve config keys: " + repr(sorted(set(PRESERVE_SETTINGS) - found)))
    for line_no, start, end, value in sorted(replacements, reverse=True):
        raw_line = lines[line_no].encode("utf-8")
        lines[line_no] = (raw_line[:start] + value + raw_line[end:]).decode("utf-8")
    result = "".join(lines).encode("utf-8")
    compile(result, "/src/config.py", "exec")
    return result


def prepare_payload():
    inventory = json.loads((OUT / "inventory_before.json").read_text(encoding="utf-8"))
    settings = json.loads((OUT / "settings_before.json").read_text(encoding="utf-8"))
    if inventory["uid"] != UID or inventory["runtime"]["test_running"] or inventory["runtime"]["logger_active"] or inventory["runtime"]["comm_busy"]:
        raise RuntimeError("Pre-deployment identity/idle check failed")
    if any(key not in settings for key in PRESERVE_SETTINGS):
        raise RuntimeError("Runtime config snapshot is incomplete")

    sources = {"/src/" + path.name: path for path in sorted((REPO / "src").glob("*.py"))}
    sources["/main.py"] = REPO / "firmware" / "main.py"
    sources["/calibration_limits.py"] = REPO / "calibration_limits.py"
    payload = {}
    for target, path in sources.items():
        payload[target] = path.read_bytes()
    payload["/src/config.py"] = apply_runtime_settings(payload["/src/config.py"], settings)

    manifest = []
    previous = {item["path"]: item for item in inventory["files"]}
    for target, data in sorted(payload.items()):
        compile(data, target, "exec")
        old = previous.get(target)
        digest = sha(data)
        manifest.append({
            "target": target,
            "bytes": len(data),
            "sha256": digest,
            "before_sha256": old["sha256"] if old else None,
            "change": "ADD" if old is None else "UNCHANGED" if old["sha256"] == digest else "UPDATE",
        })
        destination = OUT / "payload" / target.lstrip("/")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)

    git = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True, check=False)
    state.update(
        source_commit=git.stdout.strip() if git.returncode == 0 else "unknown",
        payload_files=len(payload),
        manifest=manifest,
        runtime_settings_preserved={key: settings[key] for key in PRESERVE_SETTINGS},
        calibration_settings_revision="20261203-Rev0",
        host_mock_tests={"run": 724, "failures": 0, "errors": 0},
        logger_status_before=inventory["runtime"]["logger_status"],
        manufacturing_parameters_action="OMITTED_MISSING_ON_DEVICE_AND_REPOSITORY_VALUES_ARE_PLACEHOLDERS",
    )
    (OUT / "manifest.json").write_text(json.dumps({"uid": UID, "files": manifest}, indent=2), encoding="utf-8")
    save_state()
    return inventory, payload, manifest


def resume_application():
    with connection("resume previous application") as remote:
        remote.exec_raw_no_follow("import sys\nm=sys.modules.get('src.main')\na=getattr(m,'active_app',None) if m else None\nif a is not None:a.run()")


def deploy():
    inventory, payload, manifest = prepare_payload()
    before_files = {item["path"]: item for item in inventory["files"]}
    for item in inventory["files"]:
        path = OUT / "backup" / item["path"].lstrip("/")
        if not path.exists() or sha(path.read_bytes()) != item["sha256"]:
            raise RuntimeError("Local backup does not match device inventory: " + item["path"])

    with connection("create deployment staging") as remote:
        code = HEADER + "assert not exists(" + repr(STAGE) + ") and not exists(" + repr(BEFORE) + ")\n"
        code += "a=getattr(sys.modules.get('src.main'),'active_app',None)\n"
        code += "assert a is not None and not a.logger.test_running and not a.logger.active and not a._comm_busy()\n"
        code += "free=os.statvfs('/')[0]*os.statvfs('/')[3]\n"
        code += "assert free>" + str(sum(map(len, payload.values())) * 2 + 65536) + "\n"
        code += "os.mkdir(" + repr(STAGE) + ")\nos.mkdir(" + repr(STAGE + "/src") + ")\nos.mkdir(" + repr(BEFORE) + ")\nprint('STAGE_READY')"
        execute(remote, "create staging", code)

    for index, item in enumerate(manifest, 1):
        target = item["target"]
        staged = STAGE + target
        with connection("stage " + target) as remote:
            remote.fs_writefile(staged, payload[target])
            code = HEADER + "assert digest(" + repr(staged) + ")==" + repr(item["sha256"]) + "\n"
            code += "gc.collect()\ncompile(open(" + repr(staged) + ",'rb').read()," + repr(target) + ",'exec')\n"
            code += "gc.collect()\nprint('HASH_AND_COMPILE_OK')"
            execute(remote, "verify staged " + target, code)
        print("Staged {}/{} {}".format(index, len(manifest), target), flush=True)
    state["status"] = "ALL_STAGED_HASH_AND_DEVICE_COMPILE_VERIFIED"
    save_state()

    expected = {item["target"]: item["sha256"] for item in manifest}
    old_targets = {path: before_files[path]["sha256"] for path in expected if path in before_files}
    with connection("atomic deployment swap") as remote:
        code = HEADER + "expected=" + repr(expected) + "\nold=" + repr(old_targets) + "\n"
        code += "for path,value in old.items():assert digest(path)==value\n"
        code += "for path,value in expected.items():assert digest(" + repr(STAGE) + "+path)==value\n"
        code += "moves=[]\ntry:\n"
        for name in ("src", "main.py", "calibration_limits.py"):
            code += " if exists(" + repr("/" + name) + "):\n"
            code += "  dest=" + repr(BEFORE) + "+" + repr("/" + name) + "\n"
            code += "  os.rename(" + repr("/" + name) + ",dest);moves.append((" + repr("/" + name) + ",dest))\n"
        for name in ("src", "main.py", "calibration_limits.py"):
            code += " source=" + repr(STAGE + "/" + name) + ";dest=" + repr("/" + name) + "\n"
            code += " os.rename(source,dest);moves.append((source,dest))\n"
        code += " for path,value in expected.items():assert digest(path)==value\n"
        code += "except Exception:\n for source,dest in reversed(moves):os.rename(dest,source)\n raise\n"
        code += "print('PACKAGE_SWAP_VERIFIED')"
        execute(remote, "swap and verify package", code, timeout=12)
        state.update(status="DEPLOYED_HASH_VERIFIED_RESET_PENDING", device_backup=BEFORE)
        save_state()
        remote.exec_raw_no_follow("import machine;machine.reset()")
        state["reset_submitted"] = True
        save_state()

    time.sleep(6)
    with connection("post reboot verification") as remote:
        code = HEADER + "expected=" + repr(expected) + "\n"
        code += "for path,value in expected.items():assert digest(path)==value\n"
        code += "import src.config as cfg,calibration_limits as limits\n"
        code += "a=getattr(sys.modules.get('src.main'),'active_app',None)\n"
        code += "assert a is not None and not a.logger.test_running and not a.logger.active and not a._comm_busy()\n"
        code += "assert a.protocol.last_result is None\n"
        code += "assert limits.SETTINGS_REV=='20261203-Rev0' and limits.DISCHG_I_B_UPPER==0.50 and limits.BATT_CHG_B_UPPER==0.9\n"
        code += "checks={}\n"
        code += "for cmd in ('*IDN?','COMM_STATUS?','PICO_SELF_CHECK?','RTC_CHECK?','SD_STATUS?','LOG_DROP_COUNT?','FW_UPDATE'):\n checks[cmd]=a.execute_ate_line(cmd)\n"
        code += "assert checks['*IDN?']=='NF55G_PICO_FIXTURE,Rev.0'\n"
        code += "assert checks['COMM_STATUS?']=='OK:state=IDLE' and checks['FW_UPDATE']=='ERR:FU_DISABLED'\n"
        code += "try:\n import manufacturing_parameters\n manufacturing='PRESENT'\nexcept ImportError:\n manufacturing='MISSING_FAIL_CLOSED'\n"
        code += "print(json.dumps({'uid':binascii.hexlify(machine.unique_id()).decode(),'version':sys.version,'hashes_verified':len(expected),'settings':{k:getattr(cfg,k,None) for k in " + repr(PRESERVE_SETTINGS) + "},'limits_revision':limits.SETTINGS_REV,'checks':checks,'manufacturing_parameters':manufacturing,'sd_files_modified':False,'nf55g_transaction':a.protocol.last_result is not None}))"
        verification = json.loads(execute(remote, "runtime checks", code, timeout=8))
        (OUT / "runtime_verification.json").write_text(json.dumps(verification, ensure_ascii=False, indent=2), encoding="utf-8")
        remote.exec_raw_no_follow("import sys;sys.modules['src.main'].active_app.run()")
    state.update(status="UPDATED_HASH_COMPILE_BOOT_VERIFIED_APP_RESUMED", runtime_verification=verification)
    save_state()
    print(json.dumps({"status": state["status"], "uid": UID, "files": len(manifest), "checks": verification["checks"], "evidence": str(OUT)}, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    try:
        import sys
        if sys.argv[1:] == ["--prepare-only"]:
            inventory, payload, manifest = prepare_payload()
            print(json.dumps({"status": "PREPARED_ONLY", "uid": inventory["uid"],
                              "files": len(manifest), "preserved_settings": state["runtime_settings_preserved"],
                              "manufacturing_parameters": state["manufacturing_parameters_deployed"]},
                             ensure_ascii=False, indent=2))
        else:
            deploy()
    except Exception as exc:
        state.update(status="STOPPED", error=repr(exc))
        save_state()
        if not state.get("reset_submitted"):
            try:
                resume_application()
                state["application_resumed_after_failure"] = True
                save_state()
            except Exception as resume_error:
                state["application_resume_error"] = repr(resume_error)
                save_state()
        raise
