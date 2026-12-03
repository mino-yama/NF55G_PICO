"""Safely deploy EXT_QUERY_VALUE support to the identified parent Pico."""

import argparse
import hashlib
import json
import time
from pathlib import Path

from mpremote.transport_serial import SerialTransport


ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
UID = "2d35a1e11ac125e3"
RELEASE = "NF55G_Pico_20261202_EXT_query_value_Rev0"
TARGETS = (
    "/src/calibration_acquisition.py",
    "/src/command_parser.py",
    "/src/external_instrument_contract.py",
    "/src/external_instrument_link.py",
    "/src/numeric_response.py",
)
EXPECTED_BEFORE = {
    "/src/calibration_acquisition.py": "9283e6ad726e001e5ef58a2e9b94d04ef866c69f5e15b8ae41e96fa90e70cdfe",
    "/src/command_parser.py": "504c35bbb38c27d6f318866c8dd73d3ff55adfeef021c6f533e2fa60807f62e9",
    "/src/external_instrument_contract.py": "13e449ab5a00190d4c2e36cd16eb2324d50f2f11547dc4a1fa364d921377b2ac",
    "/src/external_instrument_link.py": "9efe3a7987eb385c953ac315884dc036cdf6ea0b9591a0dac46da16865e6d1e0",
}
HEADER = """import os,sys,machine,binascii,json,hashlib,gc
assert binascii.hexlify(machine.unique_id()).decode()=='2d35a1e11ac125e3'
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
 except OSError as e:
  if e.args[0]==2:return False
  raise
"""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save(name, value):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def runtime_check(path_prefix):
    return (
        "sys.path.insert(0," + repr(path_prefix) + ")\n"
        "sys.path.insert(1,'/src')\n"
        "from numeric_response import measurement_response,NumericResponseError\n"
        "assert measurement_response(b'+1.188200E+01\\r\\n')=='11.88200'\n"
        "assert measurement_response(b'+8.050000E-01\\r\\n')=='0.8050000'\n"
        "assert measurement_response(b'-1.250000E-02\\r\\n')=='-0.01250000'\n"
        "assert measurement_response(b'+0.000000E+00\\r\\n')=='0.000000'\n"
        "assert measurement_response(b'-0.8033\\r\\n')=='-0.8033'\n"
        "for _bad in (b'OL\\r\\n',b'NaN\\r\\n',b'Inf\\r\\n',b'1.2 V\\r\\n',b'\\xff1.0\\r\\n',b'1.0\\r\\n2.0\\r\\n'):\n"
        " try:measurement_response(_bad)\n"
        " except NumericResponseError:pass\n"
        " else:raise AssertionError('bad DMM value accepted: '+repr(_bad))\n"
        "from command_parser import parse_ate_command\n"
        "_parsed=parse_ate_command(b'EXT_QUERY_VALUE 2500 MD?')\n"
        "assert _parsed.category=='EXTERNAL' and _parsed.payload['numeric_response']\n"
        "assert _parsed.payload['command']==b'MD?' and _parsed.payload['expects_response']\n"
        "_legacy=parse_ate_command(b'EXT_QUERY 2500 MD?')\n"
        "assert _legacy.payload['numeric_response'] is False\n"
        "from calibration_acquisition import measurement_reply\n"
        "class _Measurements:\n"
        " def get_calibration(self,_token):return {'value_text':'-0.8033E+00'}\n"
        "assert measurement_reply(_Measurements(),None)=='0.8033'\n"
        "print('EXT_QUERY_VALUE_RUNTIME_OK')\n"
    )


def port_for_uid():
    from serial.tools import list_ports
    ports = [port.device for port in list_ports.comports()
             if (port.serial_number or "").lower() == UID and port.vid == 0x2E8A and port.pid == 0x0005]
    assert len(ports) == 1, "Expected exactly one parent Pico by USB UID: " + repr(ports)
    return ports[0]


def session(transport, action):
    def run(code):
        output, error = transport.exec_raw(code, timeout=45)
        with (OUT / (action + "_operations.jsonl")).open("a", encoding="utf-8") as log:
            log.write(json.dumps({"code": code, "stdout": output.decode("utf-8", "replace"),
                                  "stderr": error.decode("utf-8", "replace")}, ensure_ascii=False) + "\n")
        if error:
            raise RuntimeError(error.decode("utf-8", "replace"))
        return output.decode("utf-8", "replace")

    def get(expression):
        output = run("print('__JSON__'+json.dumps(" + expression + ")+'__END__')")
        return json.loads(output.rsplit("__JSON__", 1)[1].split("__END__")[0])

    return run, get


def app_state(get):
    run_state = get("app is not None")
    assert run_state, "Normal fixture app is not running"
    return get("{'app_present':app is not None,'uid':binascii.hexlify(machine.unique_id()).decode(),'trial':app.logger.trial_id,'active':app.logger.active,'test_running':app.logger.test_running,'queue':len(app.logger.queue),'comm_busy':app._comm_busy(),'link_busy':app.external_link.busy if app.external_link else None,'sd_status':app.logger.sd_status,'drop':app.logger.drop_count,'config_sha':digest('/src/config.py'),'server_tx':bool(app.server.tx),'server_pending':len(app.server.pending)}")


def resume_app(transport, action):
    transport.exec_raw_no_follow("app.run()")
    time.sleep(1)
    output = transport.serial.read(transport.serial.in_waiting)
    (OUT / (action + "_resume_output.bin")).write_bytes(output)
    if b"Traceback" in output:
        raise RuntimeError(output.decode("utf-8", "replace"))


def prepare(transport, run, get, port):
    run(HEADER + "\napp=getattr(sys.modules.get('src.main'),'active_app',None)")
    state = app_state(get)
    assert state["uid"] == UID and state["comm_busy"] is False and state["link_busy"] is False
    assert not state["active"] and not state["test_running"], "Active test; refusing deployment"
    assert state["queue"] == 0 and not state["server_tx"] and state["server_pending"] == 0
    assert state["config_sha"] == "516aa258cfa737338e7e56d37e1bbe485eb5c1430336584654c25119fc886dbf"

    paths = get("['/src/'+n for n in os.listdir('/src') if n.endswith(('.py','.mpy'))]+['/'+n for n in os.listdir('/') if n.endswith(('.py','.mpy')) and not os.stat('/'+n)[0]&0x4000]")
    before = get("{p:digest(p) for p in " + repr(paths) + "}")
    mismatches = {target: {"expected": expected, "actual": before.get(target)}
                  for target, expected in EXPECTED_BEFORE.items()
                  if before.get(target) != expected}
    if mismatches:
        preflight_dir = OUT / "preflight_live"
        preflight_dir.mkdir(parents=True, exist_ok=True)
        for target in mismatches:
            data = transport.fs_readfile(target)
            assert sha(data) == before[target]
            destination = preflight_dir / target.lstrip("/")
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
        save("Preflight_Mismatch.json", {"uid": UID, "port": port, "runtime": state,
             "mismatches": mismatches, "all_live_hashes": before,
             "product_commands_sent": False, "files_written": False})
        raise AssertionError("Unexpected live revisions; no files written: " + repr(mismatches))
    for target, expected in EXPECTED_BEFORE.items():
        assert before.get(target) == expected, "Unexpected live file revision: " + target
    assert "/src/numeric_response.py" not in before, "numeric_response.py already exists; refusing overwrite"

    backup_dir = OUT / "backup"
    backup_dir.mkdir(parents=True, exist_ok=True)
    for path in paths:
        data = transport.fs_readfile(path)
        assert sha(data) == before[path]
        destination = backup_dir / path.lstrip("/")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)

    payload_hashes = {}
    for target in TARGETS:
        data = (ROOT / target.lstrip("/")).read_bytes()
        compile(data, target, "exec")
        payload_hashes[target] = sha(data)
        destination = OUT / "payload" / target.lstrip("/")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)

    expected = dict(before)
    expected.update(payload_hashes)
    stage = "/_ext_query_value_stage_20261202_rev0"
    backup = "/_ext_query_value_before_20261202_rev0"
    record = {"release": RELEASE, "uid": UID, "port": port, "before": before,
              "expected": expected, "payload": payload_hashes, "runtime_before": state,
              "stage": stage, "device_backup": backup,
              "product_commands_sent": False, "config_preserved": True}
    save("Preparation.json", record)
    print(json.dumps({"prepared": True, "release": RELEASE, "port": port,
                      "uid": UID, "files_before": len(before), "targets": list(TARGETS),
                      "runtime": state}, ensure_ascii=False, indent=2), flush=True)


def apply(transport, run, get):
    preparation = json.loads((OUT / "Preparation.json").read_text(encoding="utf-8"))
    assert preparation["uid"] == UID and preparation["release"] == RELEASE
    assert not (OUT / "Applied.json").exists(), "Apply already recorded"
    payload = {}
    for target in TARGETS:
        data = (OUT / "payload" / target.lstrip("/")).read_bytes()
        assert sha(data) == preparation["payload"][target]
        payload[target] = data
    current = get("{p:digest(p) for p in " + repr(list(preparation["before"])) + "}")
    assert current == preparation["before"], "Pico files changed since preparation"
    assert get("digest('/src/config.py')") == preparation["runtime_before"]["config_sha"]
    assert get("{p:digest(p) for p in " + repr(list(preparation["before"])) + "}") == preparation["before"]
    stage = preparation["stage"]
    backup = preparation["device_backup"]
    cleanup = "stage=" + repr(stage) + "\nbackup=" + repr(backup) + "\nexpected=" + repr(preparation["payload"]) + "\n"
    cleanup += "if exists(stage):\n"
    cleanup += " for p,h in expected.items():\n  q=stage+p\n  if exists(q):\n   assert digest(q)==h\n   os.remove(q)\n"
    cleanup += " assert not os.listdir(stage+'/src')\n os.rmdir(stage+'/src');os.rmdir(stage)\n"
    cleanup += "if exists(backup):\n assert not os.listdir(backup+'/src')\n os.rmdir(backup+'/src');os.rmdir(backup)\n"
    run(cleanup)
    run("assert not exists(" + repr(stage) + ") and not exists(" + repr(backup) + ")\n"
        "os.mkdir(" + repr(stage) + ");os.mkdir(" + repr(stage + "/src") + ")\n"
        "os.mkdir(" + repr(backup) + ");os.mkdir(" + repr(backup + "/src") + ")")

    for target, data in payload.items():
        remote_stage = stage + target
        transport.fs_writefile(remote_stage, data)
        run("assert digest(" + repr(remote_stage) + ")==" + repr(sha(data)) + "\n"
            "with open(" + repr(remote_stage) + ", 'rb') as f: compile(f.read(), " + repr(target) + ", 'exec')\n"
            "gc.collect()")
    run(runtime_check(stage + "/src"))

    changed = {target: sha(data) for target, data in payload.items()}
    swap = "before=" + repr({target: preparation["before"][target] for target in TARGETS if target in preparation["before"]}) + "\n"
    swap += "after=" + repr(changed) + "\nstage=" + repr(stage) + "\nbackup=" + repr(backup) + "\n"
    swap += "saved=[];installed=[]\ntry:\n"
    swap += " for p in after:\n"
    swap += "  if p in before:\n   assert digest(p)==before[p]\n   os.rename(p,backup+p);saved.append(p)\n"
    swap += "  os.rename(stage+p,p);installed.append(p)\n  assert digest(p)==after[p]\n"
    swap += "except Exception:\n"
    swap += " for p in reversed(installed):os.rename(p,stage+p)\n"
    swap += " for p in reversed(saved):os.rename(backup+p,p)\n raise\n"
    swap += "if hasattr(os,'sync'):os.sync()\n"
    run(swap)
    readback = {}
    for target, data in payload.items():
        actual = transport.fs_readfile(target)
        assert actual == data
        readback[target] = sha(actual)
    after_all = get("{p:digest(p) for p in " + repr(list(preparation["expected"])) + "}")
    assert after_all == preparation["expected"]
    assert get("digest('/src/config.py')") == preparation["runtime_before"]["config_sha"]
    save("Applied.json", {"status": "WRITTEN_READBACK_AND_ALL_HASHES_VERIFIED",
                           "uid": UID, "files": readback, "all_hashes": after_all,
                           "device_backup": backup, "config_preserved": True,
                           "product_commands_sent": False})
    print("FILES_WRITTEN_AND_VERIFIED", flush=True)


def verify(transport, run, get, port):
    preparation = json.loads((OUT / "Preparation.json").read_text(encoding="utf-8"))
    assert preparation["uid"] == UID and preparation["release"] == RELEASE
    assert (OUT / "Applied.json").exists(), "Apply evidence is missing"
    run(HEADER + "\napp=getattr(sys.modules.get('src.main'),'active_app',None)")
    state = app_state(get)
    assert state["uid"] == UID and state["active"] is False and state["test_running"] is False
    after_all = get("{p:digest(p) for p in " + repr(list(preparation["expected"])) + "}")
    assert after_all == preparation["expected"]
    run(runtime_check("/src"))
    runtime = get("{'idn':app.execute_ate_line('*IDN?'),'active':app.logger.active,'test_running':app.logger.test_running,'busy':app._comm_busy(),'sd_status':app.logger.sd_status,'drop':app.logger.drop_count,'config_sha':digest('/src/config.py')}")
    assert runtime["idn"] == "NF55G_PICO_FIXTURE,Rev.0"
    assert not runtime["active"] and not runtime["test_running"] and not runtime["busy"]
    assert runtime["config_sha"] == preparation["runtime_before"]["config_sha"]
    verification = {"status": "BOOT_HASH_RAM_AND_IDLE_VERIFIED", "release": RELEASE,
                    "uid": UID, "port": port, "all_hashes": after_all,
                    "runtime": runtime, "product_commands_sent": False,
                    "real_dmm_query": False, "ate_wire_test": False}
    save("Verification.json", verification)
    print(json.dumps(verification, ensure_ascii=False, indent=2), flush=True)


def resume_runtime(transport, run, get, port):
    run(HEADER + "\napp=getattr(sys.modules.get('src.main'),'active_app',None)")
    state = app_state(get)
    record = {"uid": UID, "port": port, "runtime": state,
              "files_written": False, "product_commands_sent": False}
    save("Runtime_Recovery.json", record)
    print(json.dumps(record, ensure_ascii=False, indent=2), flush=True)
    if state["app_present"]:
        transport.exec_raw_no_follow("app.run()")
        return True
    else:
        transport.exec_raw_no_follow("import main")
        return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("prepare", "apply", "verify", "resume"))
    action = parser.parse_args().action
    if action == "prepare":
        OUT.mkdir(parents=True, exist_ok=True)
        assert not (OUT / "Preparation.json").exists(), "Preparation evidence already exists"
    assert OUT.is_dir()
    if action == "prepare":
        for target in TARGETS:
            compile((ROOT / target.lstrip("/")).read_bytes(), target, "exec")
    port = port_for_uid()
    transport = SerialTransport(port, timeout=2)
    run, get = session(transport, action)
    app_was_active = False
    reset_on_error = False
    try:
        transport.enter_raw_repl(soft_reset=False)
        raw_repl_entered = True
        if action == "prepare":
            run(HEADER + "\napp=getattr(sys.modules.get('src.main'),'active_app',None)")
            app_was_active = get("app is not None")
            prepare(transport, run, get, port)
        elif action == "apply":
            run(HEADER + "\napp=getattr(sys.modules.get('src.main'),'active_app',None)")
            app_was_active = get("app is not None")
            state = app_state(get)
            assert state["active"] is False and state["test_running"] is False
            apply(transport, run, get)
            transport.exec_raw_no_follow("import machine;machine.reset()")
            reset_on_error = False
            raw_repl_entered = False
        elif action == "verify":
            run(HEADER + "\napp=getattr(sys.modules.get('src.main'),'active_app',None)")
            app_was_active = get("app is not None")
            verify(transport, run, get, port)
        else:
            run(HEADER + "\napp=getattr(sys.modules.get('src.main'),'active_app',None)")
            app_was_active = resume_runtime(transport, run, get, port)
    finally:
        try:
            if app_was_active and action in ("prepare", "verify", "resume"):
                resume_app(transport, action)
            elif reset_on_error:
                transport.exec_raw_no_follow("import machine;machine.reset()")
        finally:
            transport.close()
            save(action + "_Session_Closed.json", {"app_resume_submitted": app_was_active,
                 "reset_on_error": reset_on_error, "port_closed": True})


if __name__ == "__main__":
    main()