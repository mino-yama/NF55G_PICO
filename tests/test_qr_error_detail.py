"""HOSTの実Cパッカーが異常直前の桁数・値を欠落なく固定長で保存することを確認。"""
import ctypes
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest
from tests.native_build import compiler_support_args

ROOT = Path(__file__).resolve().parents[1]

class QRErrorDetailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tcc = ROOT/'tools/usb_submcu/host-test-tcc/tcc/tcc.exe'
        compiler = str(tcc) if os.name == 'nt' else shutil.which('cc')
        if not compiler:
            raise unittest.SkipTest('C compiler required')
        cls.temp = tempfile.TemporaryDirectory(prefix='qr_error_detail_')
        path = Path(cls.temp.name)
        wrapper = path/'wrapper.c'
        wrapper.write_text('''#include "qr_error_detail.h"
#ifdef _WIN32
__declspec(dllexport)
#endif
void pack(unsigned char *out, unsigned char digits, unsigned value,
          const unsigned char *report, unsigned short size) {
 qr_alt_decoder_t before={0};
 before.length=24; before.digits=digits; before.value=value;
 before.previous_modifier=4; before.previous_key=0x59;
 qr_error_detail_pack(out,QR_ALT_DIGITS,&before,report,size);
}
''', encoding='ascii')
        library = path/('detail.dll' if os.name == 'nt' else 'detail.so')
        args = [compiler, '-shared', '-I', str(ROOT/'firmware/usb_submcu_host_probe'), str(wrapper), '-o', str(library)]
        if os.name != 'nt': args.insert(2, '-fPIC')
        args[1:1] = compiler_support_args(compiler)
        subprocess.run(args, check=True, capture_output=True)
        cls.lib = ctypes.CDLL(str(library))
        cls.lib.pack.argtypes = [ctypes.c_void_p, ctypes.c_ubyte, ctypes.c_uint, ctypes.c_void_p, ctypes.c_ushort]

    @classmethod
    def tearDownClass(cls):
        if os.name == 'nt':
            import _ctypes
            _ctypes.FreeLibrary(cls.lib._handle)
        cls.lib = None
        cls.temp.cleanup()

    def test_context_and_guard_bytes(self):
        for digits, value, report in [(4, 65, bytes(8)), (5, 65381, bytes([4,0,0x59,0,0,0,0,0]))]:
            with self.subTest(digits=digits):
                buffer = ctypes.create_string_buffer(b'X'*22,22)
                self.lib.pack(ctypes.byref(buffer,1), digits,value,ctypes.create_string_buffer(report),8)
                self.assertEqual(buffer.raw[0:1]+buffer.raw[21:22], b'XX')
                data = buffer.raw[1:21]
                self.assertEqual(struct.unpack('<BBBBIBBH8s',data), (6,1,24,digits,value,4,0x59,8,report))

    def test_short_and_long_reports_bounded(self):
        for size in (0,3,8,9,64):
            with self.subTest(size=size):
                buffer = ctypes.create_string_buffer(20)
                report = bytes(range(size))
                self.lib.pack(buffer,0,0,ctypes.create_string_buffer(report),size)
                self.assertEqual(buffer.raw[10:12], struct.pack('<H',size))
                self.assertEqual(buffer.raw[12:], report[:8].ljust(8,b'\0'))

    def test_parent_retains_host_error_with_detail(self):
        # 親側の互換性は別途既存Mockも実行する。レコード自体は同じkind13・最大64以内。
        from src.qr_write_session import QRWriteSession
        class Clock:
            def ticks_ms(self): return 0
        q = QRWriteSession(Clock(),'0123456789abcdef',arm_host=True)
        q.start_trial()
        q.state='READING'
        import binascii
        raw=struct.pack('<IIBBBB64s',1,1,13,1,0,20,bytes([6,1])+bytes(18))
        q._record(b'@'+binascii.hexlify(raw))
        self.assertEqual((q.state,q.error),('ERROR','HOST_ERROR'))

if __name__ == '__main__': unittest.main()
