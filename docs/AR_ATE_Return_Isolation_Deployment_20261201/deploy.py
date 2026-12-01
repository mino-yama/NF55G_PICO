"""Deploy changed parent Pico sources while preserving its per-device config."""
import hashlib
import argparse
import json
import time
from pathlib import Path

from mpremote.transport_serial import SerialTransport


ROOT = Path(__file__).resolve().parents[2]
BASE = Path(__file__).resolve().parent
PORT = "COM14"
UID = "2d35a1e11ac125e3"
PREVIOUS = {
    "/src/logger.py": "3573a82ddf4ad19938f0d41c60ab7e4f26e3d0be56b508547d0ae68cfc541569",
    "/src/qr_write_session.py": "a29f8211c0c75663e3e8bec1a8a260729ad4ddfece7483730ca39a0434c6748a",
    "/manufacturing_parameters.py": None,
}
SOURCES = {
    "/src/logger.py": ROOT / "src/logger.py",
    "/src/qr_write_session.py": ROOT / "src/qr_write_session.py",
    "/manufacturing_parameters.py": ROOT / "manufacturing_parameters.py",
}
TAG = time.strftime("%Y%m%d_%H%M%S")
RUN = BASE / ("Run_" + TAG)
STAGE = "/_latest_src_stage_" + TAG
BACKUP = "/_latest_src_backup_" + TAG


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-only", action="store_true",
                        help="validate source files without opening COM14")
    args = parser.parse_args()
    payload = {target: source.read_bytes() for target, source in SOURCES.items()}
    candidates = {target: sha(data) for target, data in payload.items()}
    for target, data in payload.items():
        compile(data, target, "exec")
    if args.check_only:
        print(json.dumps({"status": "SOURCE_CHECK_OK", "targets": candidates}, indent=2))
        return
    if RUN.exists():
        raise RuntimeError("Evidence directory already exists: " + str(RUN))
    RUN.mkdir(parents=True)
    (RUN / "backup").mkdir()
    for target, data in payload.items():
        relative = target.lstrip("/")
        output = RUN / "payload" / relative
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(data)

    state = {
        "status": "PREPARING",
        "port": PORT,
        "uid": UID,
        "targets": candidates,
        "config_written": False,
        "product_commands_sent": False,
        "nf55g_transactions_sent": False,
    }
    operations = []

    def save():
        (RUN / "result.json").write_text(
            json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        (RUN / "operations.jsonl").write_text(
            "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in operations),
            encoding="utf-8",
        )

    header = """import os,sys,machine,binascii,hashlib,json,gc
assert binascii.hexlify(machine.unique_id()).decode()==UID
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
""".replace("UID", repr(UID))
    transport = None
    app_interrupted = False
    reboot_submitted = False

    def execute(code, timeout=30):
        stdout, stderr = transport.exec_raw(code, timeout=timeout)
        record = {
            "code": code,
            "stdout": stdout.decode("utf-8", "replace"),
            "stderr": stderr.decode("utf-8", "replace"),
        }
        operations.append(record)
        save()
        if stderr:
            raise RuntimeError(stderr.decode("utf-8", "replace"))
        return stdout.decode("utf-8", "replace")

    def evaluate(expression):
        output = execute(header + "print('@@JSON@@'+json.dumps(" + expression + ")+ '@@END@@')")
        return json.loads(output.rsplit("@@JSON@@", 1)[1].split("@@END@@", 1)[0])

    def connect():
        nonlocal transport, app_interrupted
        transport = SerialTransport(PORT, timeout=2)
        transport.enter_raw_repl(soft_reset=False)
        app_interrupted = True

    def resume_and_close():
        nonlocal transport, app_interrupted
        if transport is not None:
            if app_interrupted:
                try:
                    transport.exec_raw_no_follow(
                        "import sys; a=getattr(sys.modules.get('src.main'),'active_app',None); "
                        "a.run() if a is not None else None"
                    )
                    app_interrupted = False
                except Exception:
                    pass
            transport.close()
            transport = None

    try:
        connect()
        runtime = evaluate("""(lambda a:{
 'app_present':a is not None,
 'trial_id':a.logger.trial_id if a else None,
 'test_running':a.logger.test_running if a else None,
 'logger_active':a.logger.active if a else None,
 'logger_queue':len(a.logger.queue) if a else None,
 'comm_busy':a._comm_busy() if a else None,
 'server_tx':bool(a.server.tx) if a and a.server else None,
 'server_pending':len(a.server.pending) if a and a.server else None,
 'external_pending':a._external_pending if a else None,
 'calibration_pending':a._calibration_pending if a else None,
 'config_sha256':digest('/src/config.py')
})(getattr(sys.modules.get('src.main'),'active_app',None))""")
        state["before_runtime"] = runtime
        if not runtime["app_present"]:
            raise RuntimeError("Fixture app is not running on the target Pico")
        if runtime["comm_busy"] or runtime["server_tx"] or runtime["server_pending"]:
            raise RuntimeError("Pico has pending communication; refusing deployment")
        if runtime["external_pending"] or runtime["calibration_pending"]:
            raise RuntimeError("Pico has pending operation; refusing deployment")
        if runtime["test_running"]:
            trial_id = runtime["trial_id"]
            response = evaluate(
                "sys.modules['src.main'].active_app.execute_ate_line('TEST_END')"
            )
            if response != "OK":
                raise RuntimeError("TEST_END failed for " + str(trial_id) + ": " + repr(response))
            execute("sys.modules['src.main'].active_app.service_once()")
            closed = evaluate("""(lambda a:{
 'test_running':a.logger.test_running,
 'logger_active':a.logger.active,
 'logger_queue':len(a.logger.queue),
 'sd_status':a.logger.sd_status,
 'sd_file_open':getattr(a.logger.sd_sink,'file',None) is not None
})(sys.modules['src.main'].active_app)""")
            if (closed["test_running"] or closed["logger_active"] or closed["logger_queue"]
                    or closed["sd_file_open"]):
                raise RuntimeError("TEST_END did not close the active trial: " + repr(closed))
            state["closed_trial_id"] = trial_id
            state["test_end_response"] = response
            state["after_test_end"] = closed
            runtime.update(closed)
            runtime["test_running"] = False
            runtime["logger_active"] = False
        if runtime["logger_active"]:
            raise RuntimeError("Continuous logger is active; refusing deployment")

        old = {}
        hashes_expression = (
            "{path:(digest(path) if exists(path) else None) for path in "
            + repr(list(SOURCES)) + "}"
        )
        config_before = transport.fs_readfile("/src/config.py", chunk_size=4096)
        if sha(config_before) != runtime["config_sha256"]:
            raise RuntimeError("Pico config changed during preflight")
        (RUN / "config_preserved.py").write_bytes(config_before)
        current = evaluate(hashes_expression)
        for target in SOURCES:
            current_hash = current[target]
            if current_hash not in (PREVIOUS[target], candidates[target]):
                raise RuntimeError("Unexpected target file on Pico: " + target + " " + repr(current_hash))
            if current_hash is not None:
                data = transport.fs_readfile(target, chunk_size=4096)
                if sha(data) != current_hash:
                    raise RuntimeError("Pico readback changed during backup: " + target)
                old[target] = data
                backup_name = target.lstrip("/").replace("/", "__")
                (RUN / "backup" / backup_name).write_bytes(data)
        state["before_hashes"] = current
        state["config_sha256_preserved"] = sha(config_before)
        state["status"] = "PREFLIGHT_VERIFIED"
        save()

        transport.enter_raw_repl(soft_reset=True)
        app_interrupted = True
        reset_expression = (
            "{'uid':binascii.hexlify(machine.unique_id()).decode(),"
            "'config_sha256':digest('/src/config.py'),"
            "'source_hashes':" + hashes_expression + "}"
        )
        reset_runtime = evaluate(reset_expression)
        if reset_runtime["uid"] != UID or reset_runtime["config_sha256"] != sha(config_before):
            raise RuntimeError("Soft reset identity/config verification failed: " + repr(reset_runtime))
        if reset_runtime["source_hashes"] != current:
            raise RuntimeError("Source files changed during soft reset: " + repr(reset_runtime))
        execute("gc.collect()")
        state["soft_reset_for_ram"] = True
        state["soft_reset_verified"] = reset_runtime
        save()

        execute(
            "assert not exists(" + repr(STAGE) + ") and not exists(" + repr(BACKUP) + ")\n"
            "os.mkdir(" + repr(STAGE) + ");os.mkdir(" + repr(BACKUP) + ")"
        )
        entries = []
        for index, (target, data) in enumerate(payload.items()):
            staged = STAGE + "/" + str(index) + "_" + target.rsplit("/", 1)[-1]
            previous = BACKUP + "/" + str(index) + "_" + target.rsplit("/", 1)[-1]
            transport.fs_writefile(staged, data, chunk_size=4096)
            execute(
                "assert digest(" + repr(staged) + ")==" + repr(candidates[target]) + "\n"
                "compile(open(" + repr(staged) + ",'rb').read()," + repr(target) + ",'exec')\n"
                "gc.collect()"
            )
            entries.append({"target": target, "stage": staged, "backup": previous,
                            "before_sha256": current[target], "after_sha256": candidates[target]})

        moves = []
        code = "entries=" + repr(entries) + "\nmoves=[]\ntry:\n"
        code += " for item in entries:\n"
        code += "  path=item['target'];stage=item['stage'];backup=item['backup']\n"
        code += "  if item['before_sha256'] is not None:\n"
        code += "   assert digest(path)==item['before_sha256']\n"
        code += "   os.rename(path,backup);moves.append((path,backup))\n"
        code += "  os.rename(stage,path);moves.append((stage,path))\n"
        code += " for item in entries:assert digest(item['target'])==item['after_sha256']\n"
        code += " assert digest('/src/config.py')==" + repr(sha(config_before)) + "\n"
        code += "except Exception:\n"
        code += " for source,destination in reversed(moves):os.rename(destination,source)\n"
        code += " raise\nprint('SWAP_VERIFIED')"
        if "SWAP_VERIFIED" not in execute(code):
            raise RuntimeError("Atomic source replacement not confirmed")

        readback = {item["target"]: sha(transport.fs_readfile(item["target"], chunk_size=4096))
                    for item in entries}
        if readback != candidates:
            raise RuntimeError("Post-swap hash mismatch: " + repr(readback))
        state["status"] = "FILES_COMPILE_AND_HASH_VERIFIED_RESET_PENDING"
        state["readback_hashes"] = readback
        state["config_written"] = False
        state["config_sha256_preserved"] = sha(transport.fs_readfile("/src/config.py", chunk_size=4096))
        if state["config_sha256_preserved"] != sha(config_before):
            raise RuntimeError("Pico config changed during source update")
        save()
        transport.exec_raw_no_follow("import machine;machine.reset()")
        reboot_submitted = True
        app_interrupted = False
        transport.close()
        transport = None
        time.sleep(5)

        connect()
        post = evaluate("""(lambda a:{
 'app_present':a is not None,
 'comm_busy':a._comm_busy() if a else None,
 'logger_active':a.logger.active if a else None,
 'test_running':a.logger.test_running if a else None,
 'sd_status':a.logger.sd_status if a else None,
 'config_sha256':digest('/src/config.py'),
 'idn':a.execute_ate_line('*IDN?') if a else None
})(getattr(sys.modules.get('src.main'),'active_app',None))""")
        post_hashes = evaluate(hashes_expression)
        if post_hashes != candidates:
            raise RuntimeError("Post-reset source hash mismatch: " + repr(post_hashes))
        if post["config_sha256"] != sha(config_before):
            raise RuntimeError("Post-reset per-device config changed")
        if not post["app_present"] or post["idn"] != "NF55G_PICO_FIXTURE,Rev.0":
            raise RuntimeError("Normal fixture startup verification failed: " + repr(post))
        if post["comm_busy"] or post["logger_active"] or post["test_running"]:
            raise RuntimeError("Pico did not return to idle: " + repr(post))
        checks = evaluate("""(lambda m,l:{
 'repl_nf55_redaction':m(('','NF55','','','RAW','raw text','DEADBEEF','','','','','','','ticks=1'))[5:7]==('',''),
 'repl_ar_redaction':m(('','CAL','','AR','AR_READ','','DEADBEEF','','','','','','42','ADC=977;REF_RAW=0000002A;result=42'))[6]=='' and 'REF_RAW' not in m(('','CAL','','AR','AR_READ','','DEADBEEF','','','','','','42','ADC=977;REF_RAW=0000002A;result=42'))[13],
 'ar_integer_formatter':l('0000002A')=='42'
})(__import__('src.logger',fromlist=['_repl_mirror_row'])._repl_mirror_row,
   __import__('src.calibration_write',fromlist=['ar_reference_reply']).ar_reference_reply)""")
        if not all(checks.values()):
            raise RuntimeError("Runtime behavior verification failed: " + repr(checks))
        state.update(status="DEPLOYED_REBOOT_VERIFIED_APP_RESUMED",
                     post_reset=post, post_reset_hashes=post_hashes, runtime_checks=checks)
        save()
        transport.exec_raw_no_follow("sys.modules['src.main'].active_app.run()")
        app_interrupted = False
    except Exception as exc:
        state.update(status="STOPPED", error=repr(exc), reboot_submitted=reboot_submitted)
        save()
        raise
    finally:
        if transport is not None:
            resume_and_close()
        save()


if __name__ == "__main__":
    main()