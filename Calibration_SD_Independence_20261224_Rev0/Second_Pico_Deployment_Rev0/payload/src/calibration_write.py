# 実測値の絶対値A/VをADで書込み、受信calc_valueを追加換算せず数値だけATEへ返す。
# AR_READは製品ARを都度送信し、選択点の補正REFを小数点付き数値で返す。
# AD_READは同一試行・製品・点の直近AD応答calcを追加通信なしで返す。
import binascii
import struct

try:
    from . import config
    from .calibration_guard import check_value
    from .calibration_measurement import MeasurementError, _decimal_text
    from .nf55_decode import decode_ar
    from .models import TransactionResult
except ImportError:  # pragma: no cover
    import config
    from calibration_guard import check_value
    from calibration_measurement import MeasurementError, _decimal_text
    from nf55_decode import decode_ar
    from models import TransactionResult


SAMPLE_TARGET = ('BATT_CHG', 'A')
SAMPLE_POINT = 'A'
# レビュー版のTYPE表。S1.14B実機ではBATT_CHG/Aを先行確認した。
SAMPLE_AD_TYPES = {'DISCHG_I': b'1', 'BATT_V': b'2', 'BATT_CHG': b'4'}
DIRECT_AD_TYPES = {'DISCHG_I': b'1', 'BATT_V': b'2', 'ACDC12V_V': b'3',
                   'BATT_CHG': b'4', '12VOUT_V': b'5'}
SAMPLE_T2_MS = 1000  # AD書込みの診断期限。ARは承認済みのconfig.T2_AR_MSを使用。


def absolute_write_value(value_text):
    # 指数部の符号は維持し、数値全体の負号だけを外す。float変換前なので丸めない。
    if not _decimal_text(value_text):
        raise MeasurementError('AD_VALUE')
    return value_text[1:] if value_text.startswith('-') else value_text


def encode_ad_value(value_text):
    # ATEのA/V値をfloat32へ変換する。書込み範囲は送信直前に共通検証する。
    if not _decimal_text(value_text):
        raise MeasurementError('AD_VALUE')
    try:
        encoded = struct.pack('>f', float(value_text))
    except (OverflowError, ValueError):
        raise MeasurementError('AD_VALUE')
    if (encoded[0] & 0x7f) == 0x7f and (encoded[1] & 0x80):
        raise MeasurementError('AD_VALUE')
    # 非ゼロ入力をfloat32のゼロとして送らない。通常のfloat32丸めは許容する。
    if encoded in (b'\x00\x00\x00\x00', b'\x80\x00\x00\x00'):
        mantissa = value_text.lower().split('e')[0]
        if any(c in '123456789' for c in mantissa):
            raise MeasurementError('AD_VALUE')
    return encoded


def ad_calculated_reply(raw_calc):
    # IEEE754 float32を整数演算で正確な十進数へ展開する。追加換算・表示丸めはしない。
    # floatのstr/format桁数に依存せず、通常値・非正規化数・符号付き0を保持する。
    if (not isinstance(raw_calc, bytes) or len(raw_calc) != 8
            or any(c not in b'0123456789ABCDEFabcdef' for c in raw_calc)):
        raise ValueError('AD_CALC')
    bits = int(raw_calc, 16)
    sign = '-' if bits & 0x80000000 else ''
    exponent = (bits >> 23) & 0xff
    mantissa = bits & 0x7fffff
    if exponent == 0xff:
        raise ValueError('AD_CALC')  # NaN/Infを有効な校正応答として返さない。
    if exponent:
        mantissa |= 0x800000
    elif mantissa == 0:
        return sign + '0.0'
    power = exponent - 150 if exponent else -149
    while power < 0 and mantissa % 2 == 0:
        mantissa //= 2
        power += 1
    if power >= 0:
        return sign + str(mantissa << power) + '.0'
    places = -power
    digits = str(mantissa * (5 ** places))
    if len(digits) <= places:
        return sign + '0.' + '0' * (places - len(digits)) + digits
    return sign + digits[:-places] + '.' + digits[-places:]


def ar_reference_reply(raw_ref, decimal=False):
    # AR REF整数HEX8を正確な十進数へ変換。AR_READは明示的に.0を付ける。
    # 単位換算・float32再解釈・小数復元・AD calcによる代用は行わない。
    if (not isinstance(raw_ref, str) or len(raw_ref) != 8
            or any(c not in '0123456789ABCDEFabcdef' for c in raw_ref)):
        raise ValueError('AR_REF')
    return str(int(raw_ref, 16)) + ('.0' if decimal else '')


def parse_direct_ad(name, payload=None):
    if payload is not None:
        raise MeasurementError('AD_ARGUMENTS')
    try:
        target, point, value_text = name[3:].rsplit('_', 2)
    except ValueError:
        raise MeasurementError('AD_ARGUMENTS')
    if target not in DIRECT_AD_TYPES:
        target = next((key for key, value in DIRECT_AD_TYPES.items()
                       if value.decode() == target), None)
    if target is None:
        raise MeasurementError('AD_TYPE')
    if point not in ('A', 'B'):
        raise MeasurementError('AD_POINT')
    encode_ad_value(value_text)
    return target, point, value_text


class SampleCalibrationWrite:
    def __init__(self, measurements, protocol, cache, logger):
        self.measurements = measurements
        self.protocol = protocol
        self.cache = cache
        self.logger = logger
        self.reset()

    def reset(self):
        self.queried = {}
        self.calculated = {}  # 試行・製品・回路・点に結び付けた直近AD応答の参考値。

    def mark_queried(self, token):
        if token[2] in SAMPLE_AD_TYPES:
            self.queried[token[2:]] = token

    def _transact(self, command, data, length):
        # 読出しARと書込みADの待ち時間を分離する。再送方針はどちらも変更しない。
        t2_ms = config.T2_AR_MS if command == 'AR' else SAMPLE_T2_MS
        return self.protocol.transact(command, data, t2_ms=t2_ms, expected_length=length,
                                      allow_command_retry=False)

    def _identity_allowed(self):
        # 号機限定だけを暫定停止できる。INFO欠落・非対応FW・不正号機は許可しない。
        info = self.cache.get('INFO') or {}
        serial = info.get('UNIT_SERIAL')
        if info.get('FW_REV') != 'S1.14B':
            return False
        if not isinstance(serial, str) or len(serial) != 6 or any(c not in '0123456789' for c in serial):
            return False
        return (getattr(config, 'CALIBRATION_SAMPLE_SERIAL_CHECK_ENABLED', True) is False
                or serial == '000001')

    def execute(self, name, payload):
        # SD保存可否ではなく試験期間で判定し、保存障害でも校正処理を継続する。
        if not self.logger.test_running:
            self.calculated.clear()
            return 'ERR:CAL_NO_ACTIVE_TRIAL'
        if not self._identity_allowed():
            self.calculated.clear()
            return 'ERR:CAL_SAMPLE_IDENTITY'
        if name == 'AD_DIRECT':
            target, point, value_text = payload
            return self._write_value(target, point, value_text, direct=True)
        if name == 'CAL_WRITE':
            if payload[0][2:] != SAMPLE_TARGET or payload[1] != SAMPLE_POINT:
                return 'ERR:CAL_WRITE_TARGET'
            return self._write(*payload)
        if name == 'CAL_WRITE_LATEST':
            target, point = payload
            self.calculated.pop((target, point), None)
            if target not in SAMPLE_AD_TYPES:
                return 'ERR:CAL_WRITE_TARGET'
            try:
                token = self.measurements.latest_token(target, point)
            except MeasurementError as exc:
                return 'ERR:CAL_' + str(exc)
            return self._write(token, point, report_raw=True)
        return 'ERR:CAL_WRITE_COMMAND'

    def _write(self, token, point, report_raw=False):
        target = token[2]
        self.calculated.pop((target, point), None)
        if point != token[3]:
            return 'ERR:CAL_WRITE_TARGET'
        try:
            value_text = self.measurements.get_calibration(token)['value_text']
        except MeasurementError as exc:
            return 'ERR:CAL_' + str(exc)
        if token != self.queried.get(token[2:]):
            return 'ERR:CAL_WRITE_NOT_QUERIED'
        return self._write_value(target, point, value_text, token, report_raw)

    def _write_value(self, target, point, value_text, token=None, report_raw=False, direct=False):
        self.calculated.pop((target, point), None)
        prefix = 'AD_WRITE' if direct else 'CAL_WRITE'
        input_value_text = value_text
        try:
            value_text = absolute_write_value(value_text)
            encoded = encode_ad_value(value_text)
        except MeasurementError:
            return 'ERR:' + prefix + '_VALUE'
        if target not in DIRECT_AD_TYPES or point not in ('A', 'B'):
            return 'ERR:' + prefix + '_TARGET'
        guard_error = check_value(target, point, value_text, encoded)
        if guard_error:
            reply = 'ERR:' + prefix + '_' + guard_error
            # 拒否は未送信。測定Cache・照会済み記録は保持し、AD参考値は失効したままとする。
            self.logger.log(category='CAL', event='REJECT', result=reply,
                            detail='target={};point={};input={};value={};settings={}'.format(
                                target, point, input_value_text, value_text, self._settings_revision()))
            return reply
        value8 = binascii.hexlify(encoded).upper()
        # 製品通信の点番号への変換はここに集約する。
        type_point = DIRECT_AD_TYPES[target] + (b'1' if point == 'A' else b'2')
        try:
            result = self._transact('AD', type_point + value8, 16)
        except OSError:
            result = TransactionResult(False, 'AD', error='UART', ambiguous=True,
                                       elapsed_ms=None, response_retry_count=None)
        # 応答が異常でも書込み済みの可能性があるため、対象Cacheを再利用しない。
        if result.ok or result.ambiguous:
            if direct:
                # 直接指定値と古いDMM Cacheを混同させない。同回路のA/B取得値は失効する。
                for measurement_point in ('A', 'B'):
                    self.queried.pop((target, measurement_point), None)
                    try:
                        self.measurements.discard(self.measurements.latest_token(target, measurement_point))
                    except MeasurementError:
                        pass
            else:
                self.measurements.discard(token)
            self.cache.invalidate_many(('DATA', 'AR'))
        data = result.response_data
        written_adc = ''
        calc_raw = ''
        calc_ascii_hex = binascii.hexlify(data[8:]).decode().upper()
        if result.ok:
            try:
                if (len(data) != 16 or not data.startswith(type_point)
                        or any(c not in b'0123456789ABCDEF' for c in data[2:8])):
                    raise ValueError('AD_RESPONSE')
                written_adc = int(data[2:8], 16)
                reply = ad_calculated_reply(data[8:])
                calc_raw = data[8:].decode()
                info = self.cache.get('INFO') or {}
                self.calculated[(target, point)] = dict(value=reply, adc=written_adc, raw=calc_raw,
                    value8=value8.decode(), identity=(info.get('FW_REV'), info.get('UNIT_SERIAL')),
                    frame_hex=binascii.hexlify(result.raw_response).decode())
            except ValueError:
                # 応答の計算値が不正でも書込み済みの可能性がある。旧Cacheへ戻さない。
                result.ambiguous = True
                reply = 'ERR:' + prefix + '_RESPONSE:AMBIGUOUS=1'
        else:
            reply = 'ERR:{}_{}:AMBIGUOUS={}'.format(prefix, result.error, int(result.ambiguous))
        self._log('WRITE', reply, 'source={};target={};token={};point={};input={};value={};VALUE8={};AD_DATA={};AD_ADC={};CALC_RAW={};CALC_ASCII_HEX={};settings={}'.format(
            'ATE_DIRECT' if direct else 'MEASUREMENT_CACHE', target, token, point, input_value_text, value_text,
            value8.decode(), (type_point + value8).decode(), written_adc, calc_raw, calc_ascii_hex,
            self._settings_revision()), result)
        return reply

    @staticmethod
    def _settings_revision():
        try:
            from .calibration_guard import settings
        except ImportError:  # pragma: no cover
            from calibration_guard import settings
        return getattr(settings, 'SETTINGS_REV', 'INVALID')

    def read_calculated(self, target, point):
        # NF55Gにcalc専用読出しはないため、正常AD応答の保存値を表示する。
        # 再書込み・再測定・再計算やARによる代用を行わない。
        # SD保存可否ではなく試験期間で判定し、保存障害でも校正処理を継続する。
        if not self.logger.test_running:
            self.calculated.clear()
            return 'ERR:CAL_NO_ACTIVE_TRIAL'
        if not self._identity_allowed():
            self.calculated.clear()
            return 'ERR:CAL_SAMPLE_IDENTITY'
        if target not in DIRECT_AD_TYPES or point not in ('A', 'B'):
            return 'ERR:AD_READ_TARGET'
        record = self.calculated.get((target, point))
        info = self.cache.get('INFO') or {}
        identity = (info.get('FW_REV'), info.get('UNIT_SERIAL'))
        if record is None or record['identity'] != identity:
            self.calculated.pop((target, point), None)
            return 'ERR:AD_CALC_UNAVAILABLE'
        reply = record['value']
        self.logger.log(category='CAL', event='AD_CALC_READ', result=reply,
            raw_hex=record['frame_hex'],
            detail='source=LAST_AD_RESPONSE;target={};point={};AD_ADC={};CALC_RAW={};VALUE8={};NF55G_TX=0'.format(
                target, point, record['adc'], record['raw'], record['value8']))
        return reply

    def readback(self, target, point):
        # 同点ADの履歴がなくても製品ARを明示取得。現試行・個体確認条件は維持する。
        return self.readback_nf55(target, point, command='AR_READ', decimal=True)

    def readback_nf55(self, target, point, command='AR_NF_READ', decimal=False):
        # 共通の実AR読出し。旧診断名AR_NF_READは従来の整数書式を互換維持する。
        # SD保存可否ではなく試験期間で判定し、保存障害でも校正処理を継続する。
        if not self.logger.test_running:
            self.calculated.clear()
            return 'ERR:CAL_NO_ACTIVE_TRIAL'
        if not self._identity_allowed():
            self.calculated.clear()
            return 'ERR:CAL_SAMPLE_IDENTITY'
        if target not in DIRECT_AD_TYPES or point not in ('A', 'B'):
            return 'ERR:' + command + '_TARGET'
        if self.protocol is None:
            return 'ERR:NF55G_NOT_CONNECTED'
        try:
            result = self._transact('AR', b'', 140)
        except OSError:
            result = TransactionResult(False, 'AR', error='UART', ambiguous=True,
                                       elapsed_ms=None, response_retry_count=None)
        raw_detail = ''
        if result.ok:
            try:
                decoded = decode_ar(result.response_data)
                prefix = 'AR_{}_{}'.format(target, point)
                raw_ref = decoded[prefix + '_REF_RAW']
                read_adc = decoded[prefix + '_ADC']
                raw_detail = ';ADC={};REF_RAW={}'.format(read_adc, raw_ref)
                reply = ar_reference_reply(raw_ref, decimal=decimal)
            except (KeyError, ValueError):
                reply = 'ERR:' + command + '_RESPONSE'
        elif result.error in ('ACK_TIMEOUT', 'RESP_TIMEOUT'):
            reply = 'ERR:' + command + '_TIMEOUT'
        else:
            reply = 'ERR:{}_{}:AMBIGUOUS={}'.format(command, result.error, int(result.ambiguous))
        self._log(command, reply, 'source=NF55G_AR_RESPONSE;target={};point={}{};result={}'.format(target, point, raw_detail, reply), result)
        return reply

    def _log(self, event, reply, detail, result):
        self.logger.log(category='CAL', event=event, result=reply,
                        detail=detail + ';elapsed_ms={};ambiguous={}'.format(result.elapsed_ms, int(result.ambiguous)),
                        cmd=result.cmd, cmd_retry=result.command_retry_count, rsp_retry=result.response_retry_count,
                        raw_hex=binascii.hexlify(result.raw_response).decode())
