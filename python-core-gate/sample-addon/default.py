# SPDX-License-Identifier: GPL-2.0-or-later
"""Future actual Kodi API test. No mock xbmc modules; no external URLs."""
import sys
import xbmcaddon
import xbmcgui
import xbmcplugin
import xbmcvfs


def main():
    addon = xbmcaddon.Addon()
    handle = int(sys.argv[1])
    assert addon.getAddonInfo('id') == 'plugin.video.wiiu.offlineprobe'
    profile = xbmcvfs.translatePath('special://profile/addon_data/plugin.video.wiiu.offlineprobe/')
    assert profile and xbmcvfs.mkdirs(profile)
    marker = profile + 'probe.txt'
    with xbmcvfs.File(marker, 'w') as stream:
        assert stream.write('caffè 緑')
    with xbmcvfs.File(marker, 'r') as stream:
        assert stream.read() == 'caffè 緑'
    assert xbmcvfs.exists(marker)
    assert xbmcvfs.delete(marker)
    path = profile + 'synthetic.mp4'
    item = xbmcgui.ListItem(label='Local synthetic fixture', path=path)
    item.setProperty('IsPlayable', 'true')
    # The test harness provides this local, synthetic file; never follow user URLs.
    if len(sys.argv) > 2 and sys.argv[2] == '?play=1':
        xbmcplugin.setResolvedUrl(handle, xbmcvfs.exists(path), item)
    else:
        assert xbmcplugin.addDirectoryItem(handle, sys.argv[0] + '?play=1', item, False, 1)
        xbmcplugin.endOfDirectory(handle, True, False, False)

if __name__ == '__main__':
    main()
