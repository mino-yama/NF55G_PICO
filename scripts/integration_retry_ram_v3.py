"""V3限定RAM入口。再送受付と、応答欠落時の二重START/SS防止を記録する。"""
import binascii
import integration_qr_sim_ram as qr


class RetryQRSimulation(qr.QRSimulation):
    def __init__(self, app, token):
        self.last_attempt = None
        self.armed = None
        self.redeliveries = 0
        super().__init__(app, token)

    def route(self, line):
        text = line.decode('ascii') if isinstance(line, bytes) else line
        text = text.strip()
        parts = text.split()
        command = parts[0] if parts else ''
        if command == 'IT_RETRY_ARM':
            if len(parts) != 3 or parts[1] != self.token:
                return 'ERR:IT_RETRY_TOKEN'
            try:
                target = binascii.unhexlify(parts[2]).decode('ascii')
            except (ValueError, UnicodeError):
                return 'ERR:IT_RETRY_FORMAT'
            if self.app._comm_busy():
                return 'ERR:BUSY'
            probe_target = target in ('*IDN?', 'COMM_STATUS?')
            if not probe_target and (self.last_attempt is None or self.last_attempt[0] != target):
                return 'ERR:IT_RETRY_NOT_LAST_COMMAND'
            protected = target.split()[0] in ('TEST_START', 'TEST_END', 'QR_SCAN', 'QR_WRITE', 'IT_QR_RESTORE')
            replay = protected and isinstance(self.last_attempt[1], str) and self.last_attempt[1].startswith('OK')
            self.armed = (target, self.last_attempt[1] if replay else None)
            return 'OK:IT_RETRY_ARM:' + ('REDELIVER_ACCEPTED' if replay else 'REEXECUTE')
        # 回復確認用の識別・IDLE照会は、再送対象の記憶を上書きしない。
        if text in ('*IDN?', 'COMM_STATUS?') and self.armed is None:
            return super().route(line)
        if self.armed is not None:
            target, accepted_reply = self.armed
            self.armed = None
            if text != target:
                return 'ERR:IT_RETRY_COMMAND_MISMATCH'
            if accepted_reply is not None:
                # 製品への再SS／別試行STARTはせず、同じ指令へ直前の受付結果を再配信する。
                self.redeliveries += 1
                self.app.logger.log(category='FIXTURE', event='RETRY_REDELIVER', detail=text,
                                    result=accepted_reply)
                return accepted_reply
        if command == 'IT_QR_WRITTEN_VERIFY':
            if len(parts) != 2 or parts[1] != self.token:
                reply = 'ERR:IT_QR_TOKEN'
            elif self.baseline is None or self.trial_id != self.app.logger.trial_id:
                reply = 'ERR:IT_QR_NO_BASELINE'
            else:
                try:
                    current = self._d5()
                    expected = self.baseline[:6] + qr.TARGET[6:20] + self.baseline[20:]
                    reply = 'OK' if current == expected else 'ERR:IT_QR_NON_TARGET_MISMATCH'
                except ValueError as exc:
                    reply = 'ERR:IT_QR_STATE:' + str(exc)
        else:
            reply = super().route(line)
        self.last_attempt = (text, reply)
        return reply

    def status(self):
        result = super().status()
        result['retry_redeliveries'] = self.redeliveries
        return result


def install(app, token):
    if getattr(app, '_integration_qr_v2', None) is not None:
        raise RuntimeError('already installed')
    context = RetryQRSimulation(app, token)
    app._integration_qr_v2 = context
    return context
