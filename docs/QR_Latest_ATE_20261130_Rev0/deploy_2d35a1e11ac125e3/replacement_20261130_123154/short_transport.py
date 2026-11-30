"""保守ポートを長時間占有しない、soft resetなしの短時間REPL接続。"""
import time
from mpremote.transport_serial import SerialTransport
from mpremote.transport import TransportError
import serial.tools.list_ports

class ShortTransport(SerialTransport):
    def __init__(self, device):
        # Windows全ポート列挙は接続中の別USB機器で止まることがある。
        # 既知のRP2専用。CP210x用の列挙だけを省き、実機UIDは配置側で必ず照合する。
        original=serial.tools.list_ports.grep
        try:
            serial.tools.list_ports.grep=lambda *args,**kwargs:iter(())
            super().__init__(device,timeout=.05)
        finally:
            serial.tools.list_ports.grep=original
        self.serial.write_timeout=.5

    def read_until(self,min_num_bytes,ending,timeout=2,data_consumer=None,timeout_overall=None):
        return super().read_until(min_num_bytes,ending,timeout=2 if timeout is None else min(timeout,2),
            data_consumer=data_consumer,timeout_overall=2 if timeout_overall is None else min(timeout_overall,2))

    def enter_raw_repl(self,soft_reset=False,timeout_overall=2):
        if soft_reset:raise ValueError('Soft reset not allowed during maintenance entry')
        self.serial.write(b'\r\x03\x03')
        time.sleep(.03)
        deadline=time.monotonic()+.1
        while self.serial.in_waiting and time.monotonic()<deadline:
            self.serial.read(min(4096,self.serial.in_waiting))
        self.serial.write(b'\r\x01')
        marker=b'raw REPL; CTRL-B to exit\r\n'
        data=self.read_until(1,marker,timeout_overall=timeout_overall)
        if not data.endswith(marker):raise TransportError('No raw REPL response within 2 seconds: '+repr(data[-160:]))
        self.in_raw_repl=True
