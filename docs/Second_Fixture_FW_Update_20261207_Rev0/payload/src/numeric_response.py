# DMM数値文字列を浮動小数点へ変換せず、符号と有効桁を保って十進表記にする。


class NumericResponseError(ValueError):
    pass


def decimal_response(text):
    if not isinstance(text, str) or not text or len(text) > 64:
        raise NumericResponseError('VALUE')
    try:
        text.encode('ascii')
    except UnicodeError:
        raise NumericResponseError('VALUE')

    parts = text.lower().split('e')
    if len(parts) > 2:
        raise NumericResponseError('VALUE')
    mantissa = parts[0]
    exponent = 0
    if len(parts) == 2:
        exponent_text = parts[1]
        if exponent_text[:1] in ('+', '-'):
            exponent_digits = exponent_text[1:]
        else:
            exponent_digits = exponent_text
        if not exponent_digits or any(char not in '0123456789' for char in exponent_digits):
            raise NumericResponseError('VALUE')
        exponent = int(exponent_text)
        if not -192 <= exponent <= 192:
            raise NumericResponseError('VALUE')

    sign = ''
    if mantissa[:1] in ('+', '-'):
        sign = '-' if mantissa[0] == '-' else ''
        mantissa = mantissa[1:]
    if mantissa.count('.') > 1:
        raise NumericResponseError('VALUE')
    whole, separator, fraction = mantissa.partition('.')
    digits = whole + fraction
    if (not digits or any(char not in '0123456789' for char in digits)
            or (not whole and not fraction)):
        raise NumericResponseError('VALUE')

    decimal_point = len(whole) + exponent
    if decimal_point <= 0:
        whole, fraction = '0', '0' * (-decimal_point) + digits
    elif decimal_point >= len(digits):
        whole, fraction = digits + '0' * (decimal_point - len(digits)), '0'
    else:
        whole, fraction = digits[:decimal_point], digits[decimal_point:]
    whole = whole.lstrip('0') or '0'
    return sign + whole + '.' + (fraction or '0')


def measurement_response(raw):
    if (not isinstance(raw, bytes) or len(raw) < 3 or len(raw) > 192
            or not raw.endswith(b'\r\n') or raw.find(b'\r\n') != len(raw) - 2):
        raise NumericResponseError('FRAME')
    try:
        text = raw[:-2].decode('ascii')
    except UnicodeError:
        raise NumericResponseError('VALUE')
    return decimal_response(text)