#include "DirtyRegionSolvers.h"
#include "DirtyRegionTracker.h"
#include "dirty_policy.hpp"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include <iostream>
#include <cstdlib>
#if defined(__WIIU__)
#include <coreinit/debug.h>
#include <whb/proc.h>
static_assert(sizeof(void*)==4 && __BYTE_ORDER__==__ORDER_BIG_ENDIAN__,"PPC32 big-endian");
#endif
unsigned checks=0,failures=0;
void emit(const std::string& line){
#if defined(__WIIU__)
 OSReport("%s\n",line.c_str());
#else
 std::cout<<line<<"\n";
#endif
}
void ck(const char* name,bool ok){emit(std::string("KODI_DIRTY_CHECK ")+name+(ok?" PASS":" FAIL"));++checks;failures+=!ok;}
bool r(const CDirtyRegion& x,float a,float b,float c,float d){return x.x1==a&&x.y1==b&&x.x2==c&&x.y2==d;}
int main(){
#if defined(__WIIU__)
 WHBProcInit();
#endif
 emit("KODI_DIRTY_START provider=actual_original_solvers");
 CUnionDirtyRegionSolver u;CGreedyDirtyRegionSolver g;CDirtyRegionList out;
 auto unionTest=[&](CDirtyRegionList in){out.clear();u.Solve(in,out);};
 auto greedy=[&](CDirtyRegionList in){out.clear();g.Solve(in,out);};
 unionTest({});ck("union_empty",out.empty());
 unionTest({{8,8,8,20}});ck("union_zero",out.empty());
 unionTest({{-10,-10,0,0},{5,6,12,17},{2,2,2,9}});ck("union_neg",out.size()==1&&r(out[0],-10,-10,12,17));
 greedy({});ck("greedy_empty",out.empty());
 greedy({{0,0,10,10},{2,2,8,8}});ck("greedy_nested",out.size()==1&&r(out[0],0,0,10,10));
 greedy({{0,0,10,10},{8,8,18,18}});ck("greedy_overlap",out.size()==1&&r(out[0],0,0,18,18));
 greedy({{0,0,10,10},{109,0,119,10}});ck("greedy_below_threshold",out.size()==1&&r(out[0],0,0,119,10));
 greedy({{0,0,10,10},{110,0,120,10}});ck("greedy_threshold",out.size()==2);
 greedy({{0,0,10,10},{111,0,121,10}});ck("greedy_above_threshold",out.size()==2);
 greedy({{0,0,10,10},{500,0,510,10},{490,0,505,10}});ck("greedy_best_index",out.size()==2&&r(out[0],0,0,10,10)&&r(out[1],490,0,510,10));
 greedy({{-20,-20,-10,-10},{-12,-12,0,0}});ck("greedy_negative",out.size()==1&&r(out[0],-20,-20,0,0));
 ck("age",CDirtyRegion(0,0,1,1).UpdateAge()==1);
 CServiceBroker::CreateLogging();
 {
 kodi_dirty_policy::Policy p{DIRTYREGION_SOLVER_FILL_VIEWPORT_ALWAYS,false,CRect(0,0,320,240)};kodi_dirty_policy::Scope sc(p);
 CDirtyRegionTracker tracker(3);ck("tracker_no_solver",tracker.GetDirtyRegions().empty());tracker.SelectAlgorithm();
 auto view=tracker.GetDirtyRegions();ck("viewport_always",view.size()==1&&r(view[0],0,0,320,240));
 p.algorithm=DIRTYREGION_SOLVER_FILL_VIEWPORT_ON_CHANGE;tracker.SelectAlgorithm();ck("viewport_on_change_empty",tracker.GetDirtyRegions().empty());
 tracker.MarkDirtyRegion(CDirtyRegion(1,1,1,5));ck("tracker_ignores_zero",tracker.GetMarkedRegions().empty());
 tracker.MarkDirtyRegion(CDirtyRegion(1,2,3,4)); view=tracker.GetDirtyRegions();ck("viewport_on_change",view.size()==1&&r(view[0],0,0,320,240));
 p.viewport=CRect(5,6,100,200);view=tracker.GetDirtyRegions();ck("viewport_dynamic",view.size()==1&&r(view[0],5,6,100,200));
 tracker.CleanMarkedRegions();tracker.CleanMarkedRegions();ck("age_two_kept",tracker.GetMarkedRegions().size()==1);tracker.CleanMarkedRegions();ck("age_three_removed",tracker.GetMarkedRegions().empty());
 p.visualize=true;tracker.MarkDirtyRegion(CDirtyRegion(1,2,3,4));for(int i=0;i<19;++i)tracker.CleanMarkedRegions();ck("visualize_19",tracker.GetMarkedRegions().size()==1);tracker.CleanMarkedRegions();ck("visualize_20",tracker.GetMarkedRegions().empty());
 p.visualize=false;p.algorithm=DIRTYREGION_SOLVER_COST_REDUCTION;tracker.SelectAlgorithm();tracker.MarkDirtyRegion(CDirtyRegion(0,0,10,10));tracker.MarkDirtyRegion(CDirtyRegion(500,500,510,510));ck("tracker_greedy",tracker.GetDirtyRegions().size()==2);
 p.algorithm=DIRTYREGION_SOLVER_UNION;tracker.SelectAlgorithm();view=tracker.GetDirtyRegions();ck("tracker_union",view.size()==1&&r(view[0],0,0,510,510));
 p.algorithm=999;tracker.SelectAlgorithm();view=tracker.GetDirtyRegions();ck("tracker_fallback",view.size()==1&&r(view[0],5,6,100,200));
 }
 CServiceBroker::DestroyLogging();spdlog::shutdown();
 emit("KODI_DIRTY_RESULT checks="+std::to_string(checks)+" failure="+std::to_string(failures));
 emit(checks==25&&!failures?"KODI_DIRTY_PASS":"KODI_DIRTY_FAIL");
#if defined(__WIIU__)
 WHBProcShutdown();
#endif
 return checks==25&&!failures?0:1;
}
