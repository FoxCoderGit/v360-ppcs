"""Build account requests offline. Caller must explicitly send them later.

The application AES key is supplied by the caller from their APK. No
account passwords, tokens or embedded vendor keys are bundled here.
"""
import base64
import time
from urllib.parse import urlencode
from urllib.request import Request

BASE='https://birds-user.hapseemate.cn'
PACKAGE='com.dayunlinks.cloudbirds'


def encrypt_web_password(password, web_key):
    from cryptography.hazmat.primitives.ciphers import Cipher,algorithms,modes
    key=web_key.encode('utf-8') if isinstance(web_key,str) else web_key
    if not isinstance(key,bytes) or len(key)!=16:raise ValueError('APK web key must be 16 bytes')
    if not isinstance(password,str) or not password:raise ValueError('Account password is required')
    raw=password.encode('utf-8');padding=16-len(raw)%16
    encryptor=Cipher(algorithms.AES(key),modes.ECB()).encryptor()
    return base64.b64encode(encryptor.update(raw+bytes([padding])*padding)+encryptor.finalize()).decode('ascii')


def decrypt_web_field(value, web_key):
    """The list's DID/password are also AES-wrapped, not ready-to-use strings."""
    from cryptography.hazmat.primitives.ciphers import Cipher,algorithms,modes
    key=web_key.encode('utf-8') if isinstance(web_key,str) else web_key
    if not isinstance(key,bytes) or len(key)!=16:raise ValueError('APK web key must be 16 bytes')
    try:
        encrypted=base64.b64decode(''.join(value.split()),validate=True)
        if not encrypted or len(encrypted)%16:raise ValueError()
        dec=Cipher(algorithms.AES(key),modes.ECB()).decryptor()
        raw=dec.update(encrypted)+dec.finalize();padding=raw[-1]
        if padding not in range(1,17) or raw[-padding:]!=bytes([padding])*padding:raise ValueError()
        return raw[:-padding].decode('utf-8')
    except (ValueError,UnicodeError,TypeError):
        raise ValueError('Invalid encrypted account field') from None


def headers(token='', timestamp_ms=None, language='ru', timezone='Asia/Barnaul'):
    return {'Content-Type':'application/x-www-form-urlencoded;charset=UTF-8',
            'tk':token,'platform':'ANDROID','version':'7.2.4','appkey':PACKAGE,
            'ts':str(int(time.time()*1000) if timestamp_ms is None else timestamp_ms),
            'lang':language,'channel':'google','env':'pro','appId':'1','sysver':'36',
            'os':'1','timeZone':timezone,'sysCountryCode':'RU'}


def login_request(account,password,web_key,phone_uuid,**header_options):
    if not account or not phone_uuid:raise ValueError('Account and stable phone UUID are required')
    body={'name':account,'pwd':encrypt_web_password(password,web_key),
          'secret':'IOTCARE','phoneUuid':phone_uuid}
    return Request(BASE+'/user/loginUp',data=urlencode(body).encode('utf-8'),headers=headers(**header_options))


def devices_request(token,**header_options):
    if not token:raise ValueError('A valid account token is required')
    body={'did':'','type':'','token':token,'platform':'ANDROID'}
    return Request(BASE+'/device/suit/queryDevs.html',data=urlencode(body).encode('utf-8'),headers=headers(token,**header_options))
