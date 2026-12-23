"""Run unchanged host tests from an ASCII temporary path for Windows TCC."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime


def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path)
    args = parser.parse_args()
    output = args.output_dir or root / 'temp' / ('host_tests_' + datetime.now().strftime('%Y%m%d_%H%M%S'))
    output = output.resolve()
    output.relative_to(root)
    output.mkdir(parents=True, exist_ok=False)
    temp_root = Path(tempfile.gettempdir()).resolve()
    scratch = Path(tempfile.mkdtemp(prefix='nf55g_host_', dir=temp_root)).resolve()
    if not str(scratch).isascii():
        raise RuntimeError('The Windows temporary directory must have an ASCII path.')
    manifest = []
    try:
        def copy_file(source):
            relative = source.relative_to(root)
            destination = scratch / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
            before = hashlib.sha256(source.read_bytes()).hexdigest()
            after = hashlib.sha256(destination.read_bytes()).hexdigest()
            if before != after:
                raise RuntimeError('Copy mismatch: ' + str(relative))
            manifest.append({'path':relative.as_posix(), 'sha256':before})

        def copy_tree(relative):
            source = root / relative
            for current, directories, files in os.walk(source):
                directories[:] = [name for name in directories if name != '__pycache__' and not name.startswith('build') and name != '.git']
                for name in files:
                    if not name.endswith('.pyc'):
                        copy_file(Path(current) / name)

        for relative in ['src', 'tests', 'scripts', 'firmware/usb_submcu_external_meter_host',
                         'firmware/usb_submcu_host_probe', 'tools/usb_submcu/host-test-tcc/tcc',
                         'tools/usb_submcu/pico-sdk-2.2.0/lib/tinyusb/src']:
            copy_tree(relative)
        for source in (root / 'firmware').glob('*.py'):
            copy_file(source)
        for relative in ['calibration_limits.py', 'manufacturing_parameters.py']:
            copy_file(root / relative)
        # Host tests load the recorded PIO assembler and QR fixtures directly.
        recorded = [
            'docs/USB_SubMCU_Host_Preparation_20261111/DMM_CDC_Preparation_20261114/Relay_Development_20261120_Rev0/Link_Implementation_Rev0/rp2_v1_27_0.py',
        ]
        for relative in recorded:
            copy_file(root / relative)
        qr = root / 'docs/QR_Hardware_Integration_20261123_01'
        for source in qr.rglob('*'):
            if source.is_file() and source.suffix in ('.py', '.json') and '__pycache__' not in source.parts:
                copy_file(source)
        (output / 'Copied_File_Manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
        environment = os.environ.copy()
        tcc = scratch / 'tools/usb_submcu/host-test-tcc/tcc'
        environment['C_INCLUDE_PATH'] = str(tcc / 'include')
        environment['LIBRARY_PATH'] = str(tcc / 'lib')
        print('Verified identical input files:', len(manifest), flush=True)
        print('Test log:', output / 'Host_Mock_Tests.log', flush=True)
        with (output / 'Host_Mock_Tests.log').open('wb') as log:
            process = subprocess.run([sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
                                     cwd=scratch, env=environment, stdout=log, stderr=subprocess.STDOUT)
        text = (output / 'Host_Mock_Tests.log').read_text(encoding='utf-8', errors='replace')
        print(text[-1800:], flush=True)
        result = {'exit_code':process.returncode, 'identical_input_files':len(manifest),
                  'temporary_test_root':str(scratch), 'source_root':str(root),
                  'method':'Byte-identical copies; no test or firmware source edits.'}
        (output / 'Result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
        return process.returncode
    finally:
        # Only the newly created, validated temporary child may be removed.
        if scratch.parent == temp_root and scratch.name.startswith('nf55g_host_') and scratch != root:
            shutil.rmtree(scratch)
        else:
            raise RuntimeError('Refusing to remove unexpected temporary path.')


if __name__ == '__main__':
    sys.exit(main())
