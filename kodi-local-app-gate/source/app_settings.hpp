// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <memory>
namespace kodi_local_app {
// Impostazioni locali del solo bootstrap: non sono un CSettingsComponent completo.
class AppSettings {
public:
 AppSettings();
 ~AppSettings();
 AppSettings(const AppSettings&)=delete;
 AppSettings& operator=(const AppSettings&)=delete;
 bool Start();
 bool PlaybackEnabled() const;
 bool AutoPlay() const;
 bool Stop();
private:
 struct Impl;
 std::unique_ptr<Impl> m_impl;
};
}
