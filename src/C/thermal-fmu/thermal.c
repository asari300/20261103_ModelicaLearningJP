#include "fmi2Functions.h"
#include <math.h>
#include <string.h>
#define GUID "{7adf0b9c-812e-48df-86d2-29eea222d070}"
typedef struct { fmi2CallbackFunctions cb; int state, has_stop; double time, stop, v[5]; } Plant;
static void defaults(Plant *p) { p->state=0; p->has_stop=0; p->time=0; p->v[0]=293.15; p->v[1]=0; p->v[2]=293.15; p->v[3]=1000; p->v[4]=10; }
const char *fmi2GetTypesPlatform(void) { return "default"; }
const char *fmi2GetVersion(void) { return "2.0"; }
fmi2Status fmi2SetDebugLogging(fmi2Component c, fmi2Boolean on, size_t n, const fmi2String cats[]) { (void)on;(void)n;(void)cats; return c?fmi2OK:fmi2Error; }
fmi2Component fmi2Instantiate(fmi2String name, fmi2Type type, fmi2String guid, fmi2String resource, const fmi2CallbackFunctions *cb, fmi2Boolean visible, fmi2Boolean logging) {
 (void)resource;(void)visible;(void)logging;
 if (!name || !*name || type!=fmi2CoSimulation || !guid || strcmp(guid,GUID) || !cb || !cb->allocateMemory || !cb->freeMemory || !cb->logger) return NULL;
 Plant *p=cb->allocateMemory(1,sizeof *p); if (!p) return NULL; p->cb=*cb; defaults(p); return p;
}
void fmi2FreeInstance(fmi2Component c) { Plant *p=c; if(p) p->cb.freeMemory(p); }
fmi2Status fmi2SetupExperiment(fmi2Component c, fmi2Boolean td, fmi2Real tol, fmi2Real start, fmi2Boolean sd, fmi2Real stop) { Plant *p=c; if(!p || p->state!=0 || !isfinite(start) || (td && (!isfinite(tol)||tol<=0)) || (sd && (!isfinite(stop)||stop<start))) return fmi2Error; p->time=start;p->stop=stop;p->has_stop=sd;return fmi2OK; }
fmi2Status fmi2EnterInitializationMode(fmi2Component c) { Plant*p=c;if(!p||p->state!=0)return fmi2Error;p->state=1;return fmi2OK; }
fmi2Status fmi2ExitInitializationMode(fmi2Component c) { Plant*p=c;if(!p||p->state!=1)return fmi2Error;p->state=2;return fmi2OK; }
fmi2Status fmi2Terminate(fmi2Component c) { Plant*p=c;if(!p||p->state!=2)return fmi2Error;p->state=3;return fmi2OK; }
fmi2Status fmi2Reset(fmi2Component c) { Plant*p=c;if(!p)return fmi2Error;defaults(p);return fmi2OK; }
fmi2Status fmi2GetReal(fmi2Component c,const fmi2ValueReference vr[],size_t n,fmi2Real v[]) { Plant*p=c;if(!p||(!vr&&n)||(!v&&n)||p->state==3)return fmi2Error;for(size_t i=0;i<n;i++)if(vr[i]>4)return fmi2Error;for(size_t i=0;i<n;i++)v[i]=p->v[vr[i]];return fmi2OK; }
fmi2Status fmi2SetReal(fmi2Component c,const fmi2ValueReference vr[],size_t n,const fmi2Real v[]) { Plant*p=c;if(!p||(!vr&&n)||(!v&&n)||p->state==3)return fmi2Error;for(size_t i=0;i<n;i++){unsigned r=vr[i]; if(r>4||!isfinite(v[i])||(r>=2 && p->state==2)||(r==0 && (v[i]<1||v[i]>1000))||(r==1 && (v[i]<0||v[i]>1000000))||(r==2 && (v[i]<1||v[i]>1000))||(r>=3 && (v[i]<1e-12||v[i]>1e12))) return fmi2Error;} for(size_t i=0;i<n;i++)p->v[vr[i]]=v[i];return fmi2OK; }
fmi2Status fmi2DoStep(fmi2Component c,fmi2Real t,fmi2Real h,fmi2Boolean noRollback) { (void)noRollback; Plant*p=c;if(!p||p->state!=2||!isfinite(t)||!isfinite(h)||h<=0||t!=p->time||!isfinite(t+h)||(p->has_stop&&t+h>p->stop))return fmi2Error; double eq=p->v[0]+p->v[1]/p->v[4]; double next=p->v[2]+(eq-p->v[2])*(-expm1(-h*p->v[4]/p->v[3])); if(!isfinite(next)||next<1||next>1000)return fmi2Error;p->v[2]=next;p->time=t+h;return fmi2OK; }
#define GET_STUB(name, type) fmi2Status name(fmi2Component c,const fmi2ValueReference vr[],size_t n,type v[]){(void)c;(void)vr;(void)n;(void)v;return fmi2Error;}
#define SET_STUB(name, type) fmi2Status name(fmi2Component c,const fmi2ValueReference vr[],size_t n,const type v[]){(void)c;(void)vr;(void)n;(void)v;return fmi2Error;}
GET_STUB(fmi2GetInteger,fmi2Integer) GET_STUB(fmi2GetBoolean,fmi2Boolean) GET_STUB(fmi2GetString,fmi2String)
SET_STUB(fmi2SetInteger,fmi2Integer) SET_STUB(fmi2SetBoolean,fmi2Boolean) SET_STUB(fmi2SetString,fmi2String)
fmi2Status fmi2SetRealInputDerivatives(fmi2Component c,const fmi2ValueReference v[],size_t n,const fmi2Integer o[],const fmi2Real x[]){(void)c;(void)v;(void)n;(void)o;(void)x;return fmi2Error;}
fmi2Status fmi2GetRealOutputDerivatives(fmi2Component c,const fmi2ValueReference v[],size_t n,const fmi2Integer o[],fmi2Real x[]){(void)c;(void)v;(void)n;(void)o;(void)x;return fmi2Error;}
fmi2Status fmi2CancelStep(fmi2Component c){(void)c;return fmi2Error;}
fmi2Status fmi2GetStatus(fmi2Component c,const fmi2StatusKind s,fmi2Status*v){(void)c;(void)s;(void)v;return fmi2Error;}
fmi2Status fmi2GetRealStatus(fmi2Component c,const fmi2StatusKind s,fmi2Real*v){Plant*p=c;if(!p||!v||s!=fmi2LastSuccessfulTime)return fmi2Error;*v=p->time;return fmi2OK;}
fmi2Status fmi2GetIntegerStatus(fmi2Component c,const fmi2StatusKind s,fmi2Integer*v){(void)c;(void)s;(void)v;return fmi2Error;}
fmi2Status fmi2GetBooleanStatus(fmi2Component c,const fmi2StatusKind s,fmi2Boolean*v){Plant*p=c;if(!p||!v||s!=fmi2Terminated)return fmi2Error;*v=p->state==3;return fmi2OK;}
fmi2Status fmi2GetStringStatus(fmi2Component c,const fmi2StatusKind s,fmi2String*v){(void)c;(void)s;(void)v;return fmi2Error;}

fmi2Status fmi2GetFMUstate(fmi2Component c,fmi2FMUstate *s){(void)c;(void)s;return fmi2Error;}
fmi2Status fmi2SetFMUstate(fmi2Component c,fmi2FMUstate s){(void)c;(void)s;return fmi2Error;}
fmi2Status fmi2FreeFMUstate(fmi2Component c,fmi2FMUstate *s){(void)c;(void)s;return fmi2Error;}
fmi2Status fmi2SerializedFMUstateSize(fmi2Component c,fmi2FMUstate s,size_t*n){(void)c;(void)s;(void)n;return fmi2Error;}
fmi2Status fmi2SerializeFMUstate(fmi2Component c,fmi2FMUstate s,fmi2Byte b[],size_t n){(void)c;(void)s;(void)b;(void)n;return fmi2Error;}
fmi2Status fmi2DeSerializeFMUstate(fmi2Component c,const fmi2Byte b[],size_t n,fmi2FMUstate*s){(void)c;(void)b;(void)n;(void)s;return fmi2Error;}
fmi2Status fmi2GetDirectionalDerivative(fmi2Component c,const fmi2ValueReference u[],size_t nu,const fmi2ValueReference k[],size_t nk,const fmi2Real d[],fmi2Real r[]){(void)c;(void)u;(void)nu;(void)k;(void)nk;(void)d;(void)r;return fmi2Error;}
