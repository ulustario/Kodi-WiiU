"""Synthetic offline CPython bootstrap probe; not Kodi API bindings."""
import sys
import codecs
import wiiu_probe


def run():
    assert sys.version_info[:3] == (3, 11, 7)
    assert sys.flags.isolated == 1 and sys.flags.no_site == 1
    assert sys.getfilesystemencoding() == 'utf-8'
    assert sys.path == ['/__kodi_wiiu_offline__']
    entries = [('caffè', 'item-a'), ('緑', 'item-b')]
    result = []
    for ordinal, (label, identifier) in enumerate(entries):
        data = label.encode('utf-8', 'strict')
        assert codecs.decode(data, 'utf-8', 'strict') == label
        result.append(wiiu_probe.record(label, identifier, ordinal))
    try:
        wiiu_probe.record(123, 'invalid', 2)
    except TypeError:
        pass
    else:
        raise AssertionError('C callback accepted a wrong type')
    try:
        b'\xf0\x80'.decode('utf-8', 'strict')
    except UnicodeDecodeError:
        pass
    else:
        raise AssertionError('invalid UTF-8 accepted')
    assert result == [100, 101]
    assert 'socket' not in sys.modules and 'ssl' not in sys.modules
    return tuple(result)
