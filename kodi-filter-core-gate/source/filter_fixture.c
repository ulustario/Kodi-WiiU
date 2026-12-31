// Riuso dei soli generatori/verificatori pixel originali del gate dipendenze.
#define main KodiPreviousFilterDependencyMain
#include "../../ffmpeg-filter-gate/source/main.c"
#undef main
#include "filter_fixture.h"
_Static_assert((int)W==(int)KODI_FILTER_W&&(int)H==(int)KODI_FILTER_H,"fixture");
AVFrame* KodiFilterFixture(int64_t pts,bool constant,bool interlaced)
{
    return make_frame(pts,constant,interlaced);
}
bool KodiFilterValidatePlanar(const AVFrame* f,int w,int h,bool constant,unsigned transform)
{
    return validate_planar(f,w,h,constant,transform);
}
bool KodiFilterValidateNV12(const AVFrame* f)
{
    return validate_nv12(f);
}
