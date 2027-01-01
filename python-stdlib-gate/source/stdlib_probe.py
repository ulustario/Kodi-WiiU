"""Synthetic offline data only. No imports of Kodi API, network or entropy."""
import sys
import json
import threading
import _thread


def run():
    assert sys.version_info[:3]==(3,11,7)
    assert sys.flags.isolated==1 and sys.flags.no_site==1
    assert sys.path==['/__kodi_wiiu_offline__'] and sys.getfilesystemencoding()=='utf-8'
    assert json.__spec__.origin=='frozen' and threading.__spec__.origin=='frozen'
    assert _thread.__spec__.origin=='built-in'
    # The target does not yet link _json; prove the actual Python fallback.
    assert json.decoder.c_scanstring is None and json.scanner.c_make_scanner is None and json.encoder.c_make_encoder is None
    data={'count':2,'items':[{'id':'a','label':'caffè'},{'id':'b','label':'緑'}]}
    expected='{"count":2,"items":[{"id":"a","label":"caffè"},{"id":"b","label":"緑"}]}'
    encoded=json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf-8','strict')
    assert encoded==expected.encode('utf-8','strict') and json.loads(encoded)==data
    negatives=0
    for malformed in (b'{"count":}',b'{"items":[1,]}'):
        try:json.loads(malformed)
        except json.JSONDecodeError:negatives+=1
        else:raise AssertionError('malformed JSON accepted')
    results=[];main_ident=threading.get_ident();entered=threading.Event()
    def worker():
        current=threading.get_ident()
        assert current!=main_ident and current==_thread.get_ident()
        assert threading.current_thread() in threading.enumerate()
        parsed=json.loads(encoded)
        results.append((current,parsed['count'],json.dumps(parsed,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf-8','strict')))
        entered.set()
    t=threading.Thread(target=worker,name='wiiu-offline-probe')
    t.start()
    # A finite wait avoids silently dropping a failed worker; always join.
    event=entered.wait(5)
    t.join(5)
    assert event and not t.is_alive() and len(results)==1
    assert results[0][0]!=main_ident and results[0][1]==2 and results[0][2]==encoded
    assert 'socket' not in sys.modules and 'ssl' not in sys.modules and '_json' not in sys.modules
    return (len(encoded),negatives,len(results),int(event),int(not t.is_alive()),int(results[0][0]!=main_ident))
