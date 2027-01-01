#include "guilib/guiinfo/GUIInfoLabel.h"
#include "kodi_clog_original.h"
#include "ServiceBroker.h"
#include "label_boundary.hpp"
#include <cstdio>
#include <cstdlib>
#include <utility>
#ifdef __WIIU__
#include <coreinit/debug.h>
#include <whb/proc.h>
#endif
using KODI::GUILIB::GUIINFO::CGUIInfoLabel;
namespace {
std::string value,image;
int infoCalls=0,imageCalls=0,registerCalls=0,contextSeen=0;
std::string info(int id,int context,std::string* fallback,bool wantImage){
 contextSeen=context;
 if(id!=7&&id!=9)std::abort();
 if(fallback)*fallback="alternate";
 if(wantImage){++imageCalls;return image;}
 ++infoCalls;return value;
}
int translate(const std::string& key,int context,bool variable){
 contextSeen=context;
 if(variable)return 0;
 return key=="fixture.label"?7:0;
}
int registerVariable(const std::string& key,int context){
 contextSeen=context;++registerCalls;
 return key=="fixture.variable"?9:0;
}
std::string localize(int id,bool temp){
 if(id!=1&&id!=2)std::abort();
 return id==1?(temp?"temp-one":"regular-one"):(temp?"":"regular-two");
}
std::string addon(const std::string& id,int n){if(id!="fixture.generic"||n!=3)std::abort();return "addon-three";}
std::string feature(const std::string& ctrl,const std::string& key){if(ctrl!="fixture.controller"||key!="button")std::abort();return "feature";}
void emit(const char* line){
#ifdef __WIIU__
 OSReport("%s\n",line);
#else
 std::puts(line);
#endif
}
unsigned checks=0,failure=0;
void check(const char* label,bool pass){++checks;failure+=!pass;char line[128];std::snprintf(line,sizeof(line),"KODI_IMAGE_LABEL_CHECK %s %s",label,pass?"PASS":"FAIL");emit(line);}
}
int main(int argc,char** argv){
#ifndef __WIIU__
 if(argc==2&&std::string(argv[1])=="--no-info"){
  kodi_label::Providers empty;kodi_label::Scope scope(empty);
  CGUIInfoLabel dynamic("$INFO[fixture.label]");return 3;
 }
#endif
#ifdef __WIIU__
 WHBProcInit();
#endif
 emit("KODI_IMAGE_LABEL_START provider=actual_original_label");
 CServiceBroker::CreateLogging();
 {
 // Le etichette costanti devono funzionare senza alcun provider dinamico.
 kodi_label::Providers empty;kodi_label::Scope scope(empty);
 CGUIInfoLabel file("textures/example.png");
 check("constant_filename",file.IsConstant()&&!file.IsEmpty()&&file.GetLabel(12)=="textures/example.png");
 CGUIInfoLabel fallback("","backup.png");
 check("constant_fallback",fallback.IsEmpty()&&fallback.IsConstant()&&fallback.GetLabel(12)=="backup.png"&&fallback.GetFallback()=="backup.png");
 CGUIInfoLabel number("$NUMBER[-42]");
 check("numeric_replacement",number.IsConstant()&&number.GetLabel(0)=="-42"&&number.GetIntValue(0)==-42);
 file.SetLabel("other.png","backup.png",12);check("literal_replacement",file.GetLabel(12)=="other.png"&&file.GetFallback()=="backup.png");
 file.SetLabel("","backup.png",12);check("literal_reset_fallback",file.GetLabel(12)=="backup.png");
 auto replace=[](const std::string& s){return "<"+s+">";};
 std::string output="unchanged";
 check("missing_keyword",!CGUIInfoLabel::ReplaceSpecialKeywordReferences("plain","FIXTURE",replace,output)&&output=="unchanged");
 check("nested_keyword",CGUIInfoLabel::ReplaceSpecialKeywordReferences("A $FIXTURE[x[y]] B","FIXTURE",replace,output)&&output=="A <x[y]> B");
 std::string inplace="$FIXTURE[a]-$FIXTURE[b]";
 check("inplace_multiple",CGUIInfoLabel::ReplaceSpecialKeywordReferences(inplace,"FIXTURE",replace)&&inplace=="<a>-<b>");
 output="unchanged";
 check("malformed_first",!CGUIInfoLabel::ReplaceSpecialKeywordReferences("$FIXTURE[unclosed","FIXTURE",replace,output)&&output=="unchanged");
 output.clear();
 check("malformed_after_valid",CGUIInfoLabel::ReplaceSpecialKeywordReferences("$FIXTURE[a]/$FIXTURE[unclosed","FIXTURE",replace,output)&&output=="<a>/$FIXTURE[unclosed");
 }
 {
 // Provider di fixture espliciti, non oggetti GUI, Skin o Localize simulati.
 kodi_label::Providers p;p.info=info;p.translate=translate;p.registerVariable=registerVariable;p.localize=localize;p.addon=addon;p.feature=feature;
 kodi_label::Scope scope(p);
 CGUIInfoLabel localized("$LOCALIZE[1] $LOCALIZE[2] $NUMBER[03] $ADDON[fixture.generic 3] $FEATURE[button,fixture.controller]");
 check("ordered_special_replacement",localized.IsConstant()&&localized.GetLabel(8)=="temp-one regular-two 03 addon-three feature");
 value="alpha";CGUIInfoLabel dynamic("L$INFO[fixture.label,p$COMMA,$RBRACKET]R","backup",18);
 check("parse_context",contextSeen==0&&!dynamic.IsConstant());
 check("prefix_postfix",dynamic.GetLabel(19)=="Lp,alpha]R"&&contextSeen==19);
 const int prior=infoCalls;
 check("cached_same_value",dynamic.GetLabel(19)=="Lp,alpha]R"&&infoCalls==prior+1);
 value="beta";check("dynamic_refresh",dynamic.GetLabel(20)=="Lp,beta]R"&&contextSeen==20);
 value="";check("empty_dynamic_portion",dynamic.GetLabel(20)=="LR");
 value="one";CGUIInfoLabel pure("$INFO[fixture.label]","backup",30);
 check("dynamic_value",pure.GetLabel(30)=="one");
 value="";check("dynamic_empty_fallback",pure.GetLabel(30)=="backup");
 value="text";image="image.png";std::string alternate;
 check("image_preferred",pure.GetLabel(31,true,&alternate)=="image.png"&&imageCalls==1&&alternate=="alternate");
 image="";check("image_label_fallback",pure.GetLabel(31,true)=="text"&&imageCalls==2);
 value="x\"\\y";CGUIInfoLabel escaped("$ESCINFO[fixture.label,$LBRACKET,$RBRACKET]","",31);
 check("escape_label",escaped.GetLabel(31)=="\"[x\\\"\\\\y]\"");
 value="variable";CGUIInfoLabel var("$VAR[fixture.variable]","",37);
 check("variable_register",registerCalls==1&&contextSeen==37&&var.GetLabel(38)=="variable"&&contextSeen==38);
 CGUIInfoLabel unknown("A$VAR[missing]Z","",40);
 check("unknown_variable",registerCalls==2&&unknown.GetLabel(40)=="AZ");
 CGUIInfoLabel malformed("A$INFO[fixture.label","",41);
 check("malformed_label",malformed.IsConstant()&&malformed.GetLabel(41)=="A");
 }
 CServiceBroker::DestroyLogging();spdlog::shutdown();
 char result[96];std::snprintf(result,sizeof(result),"KODI_IMAGE_LABEL_RESULT checks=%u failure=%u",checks,failure);emit(result);
 emit(failure?"KODI_IMAGE_LABEL_FAIL":"KODI_IMAGE_LABEL_PASS");
#ifdef __WIIU__
 WHBProcShutdown();
#endif
 return failure?1:0;
}
