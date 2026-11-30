"""Deploy the QR initialization fallback to the verified parent Pico only."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from mpremote.transport_serial import SerialTransport

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/QR_Init_Recovery_Deployment_20261130"
PORT = "COM6"
DEVICE_ID = "69f7d45962cfdfad"
OLD_MAIN_SHA256 = "fe3f2c9bc44b321e3531a7df40cc63d6160b02b592182283e97dccb9b4ebea7f"
CONFIG_SHA256 = "2f130267ace958100ca5b3acbb4d10048b4ff858093ae8e78bb6ce379745c663"
NEW_MAIN_SHA256 = "3ff511f2b22cb9064ebe3d5e366331a94c892f6db67be55574b11257cbaF779f".lower()
TARGET = "/src/main.py"
STAGE = "/src/main_qr_init_stage_20261130.py"
DEVICE_BACKUP = "/src/main_qr_init_before_20261130.py"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("deploy", "verify"))
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    transport = SerialTransport(PORT, timeout=2)
    try:
        transport.enter_raw_repl(soft_reset=False)

        def execute(code):
            out, err = transport.exec_raw(code, timeout=30)
            with (OUT / "operations.jsonl").open("a", encoding="utf-8") as log:
                log.write(json.dumps({
                    "time": datetime.now(timezone.utc).isoformat(),
                    "action": args.action,
                    "code": code,
                    "stdout": out.decode("utf-8", "replace"),
                    "stderr": err.decode("utf-8", "replace"),
                }, ensure_ascii=False) + "\n")
            if err:
                raise RuntimeError(err.decode("utf-8", "replace"))
            return out.decode("utf-8")

        def evaluate(expression):
            output = execute(header + "print(json.dumps(" + expression + "))")
            return json.loads(output.strip().splitlines()[-1])

        header = '''import sys, os, machine, binascii, hashlib, json
def digest(path):
 h=hashlib.sha256()
 with open(path,"rb") as f:
  while True:
   b=f.read(512)
   if not b: break
   h.update(b)
 return binascii.hexlify(h.digest()).decode()
def maybe_digest(path):
 try: return digest(path)
 except OSError as e:
  if e.args[0] == 2: return None
  raise
'''
        identity = evaluate("binascii.hexlify(machine.unique_id()).decode()")
        if identity != DEVICE_ID:
            raise RuntimeError("Unexpected Pico unique_id: " + identity)

        if args.action == "deploy":
            candidate = (ROOT / "src/main.py").read_bytes()
            if sha(candidate) != NEW_MAIN_SHA256:
                raise RuntimeError("Workspace candidate hash changed")
            backup = transport.fs_readfile(TARGET)
            if sha(backup) != OLD_MAIN_SHA256:
                raise RuntimeError("Device main.py differs from verified baseline")
            config = transport.fs_readfile("/src/config.py")
            if sha(config) != CONFIG_SHA256:
                raise RuntimeError("Device config differs from verified baseline")
            (OUT / "backup_src_main.py").write_bytes(backup)
            (OUT / "backup_src_config.py").write_bytes(config)
            (OUT / "payload_src_main.py").write_bytes(candidate)

            status = evaluate(
                "(lambda a: {'app_present':a is not None,'test_running':a.logger.test_running if a else None,'logger_active':a.logger.active if a else None,'recovery_pending':a.logger.recovery_pending if a else None,'comm_busy':a._comm_busy() if a else None})(getattr(sys.modules.get('src.main'),'active_app',None))")
            if status["app_present"] and any(status[key] for key in (
                    "test_running", "logger_active", "recovery_pending", "comm_busy")):
                raise RuntimeError("Pico application is not idle: " + repr(status))

            execute(header + "assert digest(" + repr(TARGET) + ")==" + repr(OLD_MAIN_SHA256) +
                    "\nassert digest('/src/config.py')==" + repr(CONFIG_SHA256) +
                    "\nassert maybe_digest(" + repr(STAGE) + ") is None\nassert maybe_digest(" +
                    repr(DEVICE_BACKUP) + ") is None")
            transport.fs_writefile(STAGE, candidate)
            execute(header + "assert digest(" + repr(STAGE) + ")==" + repr(NEW_MAIN_SHA256) +
                    "\ncompile(open(" + repr(STAGE) + ", 'rb').read()," + repr(TARGET) + ", 'exec')")

            swap = header + "target=" + repr(TARGET) + "\nstage=" + repr(STAGE) + "\nbackup=" + repr(DEVICE_BACKUP) + "\n"
            swap += "assert digest(target)==" + repr(OLD_MAIN_SHA256) + "\n"
            swap += "assert digest('/src/config.py')==" + repr(CONFIG_SHA256) + "\n"
            swap += '''os.rename(target,backup)
try:
 os.rename(stage,target)
 assert digest(target)==''' + repr(NEW_MAIN_SHA256) + '''
 compile(open(target,'rb').read(),target,'exec')
except Exception:
 if maybe_digest(target) is not None: os.rename(target,stage)
 os.rename(backup,target)
 raise
print('SWAP_VERIFIED')
'''
            if "SWAP_VERIFIED" not in execute(swap):
                raise RuntimeError("Atomic replacement was not confirmed")
            readback = transport.fs_readfile(TARGET)
            if sha(readback) != NEW_MAIN_SHA256:
                raise RuntimeError("Device readback hash mismatch")
            (OUT / "readback_src_main.py").write_bytes(readback)
            if sha(transport.fs_readfile("/src/config.py")) != CONFIG_SHA256:
                raise RuntimeError("Device config changed unexpectedly")
            (OUT / "applied.json").write_text(json.dumps({
                "status": "APPLIED_READBACK_VERIFIED_RESET_PENDING",
                "port": PORT,
                "unique_id": identity,
                "target": TARGET,
                "old_sha256": OLD_MAIN_SHA256,
                "new_sha256": NEW_MAIN_SHA256,
                "config_sha256_preserved": CONFIG_SHA256,
                "device_backup": DEVICE_BACKUP,
                "product_commands_sent": False,
                "reset_submitted": False,
            }, indent=2), encoding="utf-8")
            transport.exec_raw_no_follow("import machine; machine.reset()")
            applied = json.loads((OUT / "applied.json").read_text(encoding="utf-8"))
            applied["status"] = "APPLIED_READBACK_VERIFIED_RESET_SUBMITTED"
            applied["reset_submitted"] = True
            (OUT / "applied.json").write_text(json.dumps(applied, indent=2), encoding="utf-8")
            print("APPLIED_AND_READBACK_VERIFIED; RESET_SUBMITTED", flush=True)
            return

        expected = evaluate(
            "{'unique_id':binascii.hexlify(machine.unique_id()).decode(),'main_sha256':digest(" +
            repr(TARGET) + "),'config_sha256':digest('/src/config.py')}")
        if expected != {"unique_id": DEVICE_ID, "main_sha256": NEW_MAIN_SHA256,
                        "config_sha256": CONFIG_SHA256}:
            raise RuntimeError("Post-reset file identity mismatch: " + repr(expected))
        boot = evaluate(
            "(lambda a: {'app_present':a is not None,'qr_error':getattr(a,'qr_error',None) if a else None,'qr_transport_ready':getattr(getattr(a,'qr_write',None),'transport',None) is not None if a else False,'ate_uart_present':a.ate_uart is not None if a else False,'sd_status':a.logger.sd_status if a else None,'comm_busy':a._comm_busy() if a else None})(getattr(sys.modules.get('src.main'),'active_app',None))")
        if not boot["app_present"] or not boot["qr_transport_ready"] or not boot["ate_uart_present"]:
            raise RuntimeError("Normal app startup verification failed: " + repr(boot))
        if boot["qr_error"] is not None:
            raise RuntimeError("QR initialized with an error: " + repr(boot["qr_error"]))
        idn = evaluate("sys.modules['src.main'].active_app.execute_ate_line('*IDN?')")
        if idn != "NF55G_PICO_FIXTURE,Rev.0":
            raise RuntimeError("Local ATE ID query failed: " + repr(idn))
        (OUT / "runtime_verification.json").write_text(json.dumps({
            "status": "BOOT_VERIFIED_APP_RESUMED",
            "unique_id": identity,
            "file_hashes_verified": expected,
            "boot": boot,
            "local_ate_idn": idn,
            "product_commands_sent": False,
            "nf55g_transactions_sent": False,
        }, indent=2), encoding="utf-8")
        transport.exec_raw_no_follow("sys.modules['src.main'].active_app.run()")
        print("BOOT_AND_ATE_IDN_VERIFIED; APP_LOOP_RESUMED", flush=True)
    finally:
        transport.close()


if __name__ == "__main__":
    main()