// Riusa esattamente il gate precedente (solo entrypoint rinominato).
#define main KodiPreviousPlatformLogGateMain
#include "../../kodi-platform-log-gate/source/main.cpp"
#undef main
bool KodiPreviousPlatformLogRun()
{
    return run();
}
