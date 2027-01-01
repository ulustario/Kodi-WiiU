"""Synthetic offline XML, no real addon or external entities."""
import sys
import pyexpat
import _elementtree
import xml.etree.ElementTree as ET

FIXTURE=b'''<addon id="plugin.video.wiiu.offlineprobe" version="1.2.3"><requires><import addon="xbmc.python" version="3.0.0"/></requires><extension point="xbmc.python.pluginsource" library="default.py"><provides>video</provides></extension><metadata xmlns:p="urn:offline-probe"><p:summary>caff\xc3\xa8 &amp; \xe6\x97\xa5</p:summary></metadata></addon>'''

def run():
    assert sys.path==['/__kodi_wiiu_offline__']
    assert pyexpat.__spec__.origin==_elementtree.__spec__.origin=='built-in'
    assert ET.__spec__.origin=='frozen'
    assert ET.Element is _elementtree.Element and ET.XMLParser is _elementtree.XMLParser
    root=ET.fromstring(FIXTURE)
    assert root.tag=='addon' and root.attrib=={'id':'plugin.video.wiiu.offlineprobe','version':'1.2.3'}
    assert root.find('./requires/import').attrib=={'addon':'xbmc.python','version':'3.0.0'}
    assert root.find('./extension/provides').text=='video'
    assert root.find('./metadata/{urn:offline-probe}summary').text=='caffè & 日'
    parser=pyexpat.ParserCreate(namespace_separator='}')
    starts=[];ends=[];chars=[]
    parser.StartElementHandler=lambda name,attrs:starts.append((name,attrs))
    parser.EndElementHandler=ends.append
    parser.CharacterDataHandler=chars.append
    for pos in range(0,len(FIXTURE),7):parser.Parse(FIXTURE[pos:pos+7],False)
    parser.Parse(b'',True)
    expected=['addon','requires','import','extension','provides','metadata','urn:offline-probe}summary']
    assert [name for name,_ in starts]==expected
    assert ends==['import','requires','provides','extension','urn:offline-probe}summary','metadata','addon']
    assert ''.join(chars)=='videocaffè & 日'
    n=0
    for bad in (b'<a><b></a>',b'<a>'):
        try: ET.fromstring(bad)
        except ET.ParseError: n+=1
        else: raise AssertionError('Malformed offline XML accepted')
        try: pyexpat.ParserCreate().Parse(bad,True)
        except pyexpat.ExpatError: n+=1
        else: raise AssertionError('Malformed offline XML accepted')
    return len(starts),len(ends),n,len('caffè & 日'.encode('utf-8')),1
