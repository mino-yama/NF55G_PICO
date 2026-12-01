"""HOST実装のCデコーダを実行し、Alt数字→文字→ASCIIの経路を検証する。"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tests.test_usb_submcu_qr_alt_decoder import NativeQRDecoderTests, reports_for

OUT = Path(__file__).resolve().parent
assert not (OUT / 'Alt_ASCII_Verification_Rev0.json').exists()
PREFIX = 'US250A-CGXE-009491-101'
SUFFIX = '2601000001'

def alt_digits(digits):
    reports = []
    for digit in digits:
        key = 0x62 if digit == '0' else 0x58 + int(digit)
        reports += [bytes([4, 0, key, 0, 0, 0, 0, 0]), bytes([4, 0, 0, 0, 0, 0, 0, 0])]
    return reports + [bytes(8)]

cases = []
for revision, expected, error in [('A5.', 'A5.', 0), ('A5\uff65', 'A5.', 0), ('A5\u30fb', None, 7)]:
    text = PREFIX + revision + SUFFIX
    cases.append((revision, reports_for(text), PREFIX + expected + SUFFIX if expected else None, error,
                  [f'{ord(c):05d}' for c in revision]))
for digits in ['65', '065', '0065', '000065']:
    cases.append(('A with Alt+' + digits, alt_digits(digits), None, 6, [digits]))
cases.append(('ASCII digit 5 via Alt+00053', reports_for(PREFIX+'A55'+SUFFIX), PREFIX+'A55'+SUFFIX, 0, ['00053']))

results = []
NativeQRDecoderTests.setUpClass()
try:
    for name, reports, expected, expected_error, digits in cases:
        decoder = NativeQRDecoderTests()
        decoder.setUp()
        replies = decoder.replay(reports)
        error = decoder.lib.qr_test_error(decoder.state)
        wanted = [(1, expected)] if expected is not None else [(2, None)]
        passed = replies == wanted and error == expected_error
        results.append({'case': name, 'alt_decimal_input': digits, 'results': replies,
                        'error_code': error, 'expected_error': expected_error, 'pass': passed})
finally:
    NativeQRDecoderTests.tearDownClass()

source = ROOT / 'firmware/usb_submcu_host_probe/qr_alt_decoder.c'
result = {'method': 'Compile actual HOST C decoder into native DLL and replay synthetic HID reports',
          'hardware_accessed': False, 'firmware_written': False,
          'source': str(source.relative_to(ROOT)),
          'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
          'cases': results, 'pass': all(r['pass'] for r in results)}
(OUT / 'Alt_ASCII_Verification_Rev0.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf8')
for r in results:
    print(ascii(r))
assert result['pass'], 'C decoder behavior differs from expected results'
print(f'PASS {len(results)}/{len(results)}')
