"""Synthetic offline bytes only, real original CPython _struct/_json."""
import sys
import struct
import _struct
import json
import _json


def run():
    assert sys.version_info[:3]==(3,11,7)
    assert sys.flags.isolated==1 and sys.flags.no_site==1 and sys.path==['/__kodi_wiiu_offline__']
    assert sys.getfilesystemencoding()=='utf-8'
    assert struct.__spec__.origin=='frozen' and json.__spec__.origin=='frozen'
    assert _struct.__spec__.origin=='built-in' and _json.__spec__.origin=='built-in'
    assert struct.pack is _struct.pack and struct.unpack is _struct.unpack
    big=struct.pack('>IhB',0x12345678,-2,0x5a)
    little=struct.pack('<IhB',0x12345678,-2,0x5a)
    assert big==bytes.fromhex('12345678fffe5a') and little==bytes.fromhex('78563412feff5a')
    assert struct.unpack('>IhB',big)==struct.unpack('<IhB',little)==(0x12345678,-2,0x5a)
    buf=bytearray(b'__'+b'\x00'*7+b'__');struct.pack_into('>IhB',buf,2,0x12345678,-2,0x5a)
    assert buf==b'__'+big+b'__' and struct.unpack_from('>IhB',buf,2)==(0x12345678,-2,0x5a)
    assert struct.calcsize('>IhB')==7
    native=struct.pack('=I',0x12345678)
    assert native==(big[:4] if sys.byteorder=='big' else little[:4])
    negatives=0
    for action in (lambda:struct.unpack('>I',b'\0'),lambda:struct.pack('B',256),lambda:struct.unpack_from('>I',b'\0'*4,1)):
        try:action()
        except struct.error:negatives+=1
        else:raise AssertionError('malformed binary accepted')
    # These are genuine C accelerator functions, not a pure Python fallback.
    assert json.decoder.c_scanstring is _json.scanstring
    assert json.scanner.make_scanner is _json.make_scanner
    assert json.encoder.c_make_encoder is _json.make_encoder
    scanned,end=_json.scanstring('"caffè"',1,True)
    assert scanned=='caffè' and end==len('"caffè"')
    data={'count':2,'items':[{'id':'a','label':'caffè'},{'id':'b','label':'緑'}]}
    expected='{"count":2,"items":[{"id":"a","label":"caffè"},{"id":"b","label":"緑"}]}'
    encoded=json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf-8','strict')
    assert encoded==expected.encode('utf-8','strict') and json.loads(encoded)==data
    json_neg=0
    for malformed in (b'{"count":}',b'{"items":[1,]}'):
        try:json.loads(malformed)
        except json.JSONDecodeError:json_neg+=1
        else:raise AssertionError('malformed JSON accepted')
    assert 'socket' not in sys.modules and 'ssl' not in sys.modules and '_hashlib' not in sys.modules
    return (len(big),len(little),len(encoded),json_neg,negatives,struct.calcsize('@P'),int(sys.byteorder=='big'),1)
