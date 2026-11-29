"""RAM限定の疑似QR入力。通常QR_WRITEを使用し、元UNIT3欄だけの明示復元を提供。"""
import binascii
import struct

LABEL = 'US250A-CGXE-009491-101A032601000002'
TARGET = b'FFFFFFA03 2601000002' + b'F'*30


class SimulatedQRPort:
    def __init__(self, clock, original):
        self.clock, self.original = clock, original
        self.rx = bytearray()
        self.pending = b''
        self.seq = 0
        self.scans = 0
        self.discarded_real_bytes = 0

    def _record(self, kind, payload):
        self.seq += 1
        return b'@'+binascii.hexlify(struct.pack('<IIBBBB64s',self.seq,
            self.clock.ticks_ms() & 0xffffffff,kind,1,0,len(payload),payload))+b'\n'

    def any(self):
        # 実HOSTは試験経路から除外するが、受信bufferを放置して満杯にしない。
        if self.original is not None:
            for _ in range(2):
                n=self.original.any()
                if not n:break
                self.discarded_real_bytes += len(self.original.read(min(512,n)) or b'')
            self.original.take_error()
        return len(self.rx)

    def take_error(self):
        return None

    def read(self, count=1):
        result=bytes(self.rx[:count])
        self.rx=self.rx[count:]
        return result

    def write(self, data):
        self.pending += bytes(data)
        while b'\n' in self.pending:
            line,self.pending=self.pending.split(b'\n',1)
            if not line:continue
            if len(line)!=25 or line[:1]!=b'A':raise OSError('Invalid simulated QR ARM')
            host=line[1:]
            self.rx.extend(self._record(16,host+b'\0'))
            self.rx.extend(self._record(17,host+LABEL.encode('ascii')))
            self.scans += 1
        return len(data)


class QRSimulation:
    def __init__(self,app,token):
        if not token or any(c not in '0123456789abcdef' for c in token):raise ValueError('bad run token')
        if app.logger.active or app.logger.test_running or app._comm_busy():raise RuntimeError('app busy')
        self.app,self.token=app,token
        self.original_route=app._execute_ate_line
        self.original_port=app.qr_write.transport
        self.original_arm=app.qr_write.arm_host
        self.port=SimulatedQRPort(app.clock,self.original_port)
        self.baseline=None
        self.trial_id=None
        self.restore_sent=False
        self.restore_verified=False
        self.writes=0
        self.restores=0
        self.detached=False
        app.qr_write.cancel()
        app.qr_write.transport=self.port
        app.qr_write.arm_host=True
        app._execute_ate_line=self.route

    def _d5(self):
        tx=self.app.protocol.last_result
        if tx is None or not tx.ok or tx.ambiguous or tx.cmd!='D5' or len(tx.response_data)!=100:
            raise ValueError('fresh successful D5 required')
        if not self.app.cache.is_valid('INFO'):raise ValueError('INFO cache invalid')
        return tx.response_data

    def route(self,line):
        text=line.decode('ascii') if isinstance(line,bytes) else line
        parts=text.strip().split()
        command=parts[0] if parts else ''
        if command.startswith('IT_QR_'):
            if len(parts)!=2 or parts[1]!=self.token:return 'ERR:IT_QR_TOKEN'
            a=self.app
            if not a.logger.test_running:return 'ERR:IT_QR_NO_TRIAL'
            if a._comm_busy():return 'ERR:BUSY'
            try:
                if command=='IT_QR_BASELINE':
                    saved=self._d5()
                    if saved[:6]!=b'S1.14B' or saved[14:20]!=b'000001':return 'ERR:IT_QR_SAMPLE'
                    self.baseline=saved
                    self.trial_id=a.logger.trial_id
                    self.restore_sent=self.restore_verified=False
                    return 'OK:IT_QR_BASELINE:'+binascii.hexlify(saved).decode()
                if self.baseline is None or self.trial_id!=a.logger.trial_id:return 'ERR:IT_QR_NO_BASELINE'
                current=self._d5()
                if command=='IT_QR_RESTORE':
                    if self.restore_sent:return 'ERR:IT_QR_RESTORE_CONSUMED'
                    expected=self.baseline[:6]+TARGET[6:20]+self.baseline[20:]
                    if current!=expected:return 'ERR:IT_QR_NON_TARGET_MISMATCH'
                    data=b'F'*6+self.baseline[6:20]+b'F'*30
                    self.restore_sent=True
                    result=a.dispatcher.execute_control('SERIAL_SET_RAW',data)
                    self.restores += 1
                    return a._record_result(result)
                if command=='IT_QR_VERIFY':
                    if not self.restore_sent or current!=self.baseline:return 'ERR:IT_QR_RESTORE_VERIFY'
                    self.restore_verified=True
                    return 'OK'
                return 'ERR:IT_QR_UNKNOWN'
            except (ValueError, OSError) as exc:
                return 'ERR:IT_QR_STATE:'+str(exc)
        if command=='QR_WRITE':
            a=self.app
            if (self.baseline is None or self.trial_id!=a.logger.trial_id or
                a.qr_write.raw!=LABEL or a.qr_write.data!=TARGET or self.restore_sent):
                return 'ERR:IT_QR_WRITE_GUARD'
            self.writes += 1
        return self.original_route(line)

    def status(self):
        return {'scans':self.port.scans,'writes':self.writes,'restores':self.restores,
            'restore_verified':self.restore_verified,'trial_id':self.trial_id,
            'baseline_hex':binascii.hexlify(self.baseline).decode() if self.baseline else None,
            'discarded_real_bytes':self.port.discarded_real_bytes,'detached':self.detached}

    def detach(self):
        if self.app._comm_busy():raise RuntimeError('cannot detach during communication')
        self.app.qr_write.cancel()
        self.app.qr_write.transport=self.original_port
        self.app.qr_write.arm_host=self.original_arm
        self.app._execute_ate_line=self.original_route
        self.detached=True


def install(app,token):
    if getattr(app,'_integration_qr_v2',None) is not None:raise RuntimeError('already installed')
    context=QRSimulation(app,token)
    app._integration_qr_v2=context
    return context
