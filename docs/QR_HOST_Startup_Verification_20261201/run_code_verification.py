"""Record bounded, hardware-free source verification and input hashes."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone
CASE = Path(__file__).resolve().parent
ROOT = CASE.parents[1]
commands = [
    ('QR_Startup_Evidence.log', [sys.executable, '-B', str(CASE / 'test_qr_startup_evidence.py'), '-v']),
    ('Host_Mock_Regression.log', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-v']),
]
state = {'time_utc': datetime.now(timezone.utc).isoformat(), 'python': sys.version,
         'base_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
         'git_status_before': subprocess.check_output(['git', 'status', '--short'], cwd=ROOT, text=True),
         'hardware_access': False, 'production_source_modified': False, 'runs': [], 'sha256': {}}
files = ['src/main.py', 'src/qr_write_session.py', 'src/qr_pio_rx.py', 'src/config.py',
         'src/external_instrument_link.py', 'firmware/usb_submcu_host_probe/main.c',
         'firmware/usb_submcu_host_probe/qr_arm_gate.c', 'firmware/usb_submcu_host_probe/CMakeLists.txt',
         'firmware/usb_submcu_external_meter_host/relay_main.c',
         'firmware/usb_submcu_external_meter_host/relay_host.c',
         'firmware/usb_submcu_external_meter_host/CMakeLists.txt']
for name in files:
    state['sha256'][name] = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
for logname, command in commands:
    path = CASE / logname
    if path.exists():
        raise RuntimeError('Refusing to overwrite evidence: ' + str(path))
    result = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            encoding='utf-8', errors='replace', timeout=180,
                            env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONIOENCODING': 'utf-8'})
    path.write_text(result.stdout, encoding='utf-8')
    state['runs'].append({'command': command, 'log': logname, 'exit_code': result.returncode})
    print(logname, 'exit_code=', result.returncode, '\n' + '\n'.join(result.stdout.splitlines()[-5:]))
(CASE / 'Code_Verification_Manifest.json').write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding='utf-8')
sys.exit(int(any(run['exit_code'] for run in state['runs'])))
