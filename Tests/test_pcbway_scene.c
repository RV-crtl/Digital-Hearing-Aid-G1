/* H24-C: exhaustive fixed-seed classification and adaptive update invariants.
 * Synthetic feature inputs only; no acoustic, medical or MCU performance claim. */
#include "g1_scene_ml.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <limits.h>
static uint32_t rng=0x38de9517u;
static uint8_t next(void){rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;return (uint8_t)rng;}
static uint32_t d(const uint16_t c[3],const uint8_t x[3]){
 uint32_t r=0;for(unsigned k=0;k<3;k++){int32_t z=(int32_t)c[k]-x[k];r+=(uint32_t)(z*z);}return r;
}
static unsigned oracle(const G1SceneLearner *m,const uint8_t x[3],unsigned *margin){
 uint32_t ds[3];for(unsigned i=0;i<3;i++)ds[i]=d(m->centre[i],x);
 unsigned best=0;for(unsigned i=1;i<3;i++)if(ds[i]<ds[best])best=i;
 uint32_t second=UINT32_MAX;for(unsigned i=0;i<3;i++)if(i!=best&&ds[i]<second)second=ds[i];
 *margin=(second-ds[best])*100u/(second+1u);return best;
}
int main(void){
 G1SceneLearner seed;G1Scene_Init(&seed);uint32_t total=0,adapt=0,counts[3]={0};
 for(unsigned e=0;e<256;e++)for(unsigned z=0;z<256;z++)for(unsigned c=0;c<256;c++){
   G1SceneLearner m=seed;uint8_t x[3]={(uint8_t)e,(uint8_t)z,(uint8_t)c};unsigned margin,expected=oracle(&seed,x,&margin);
   unsigned actual=G1Scene_Observe(&m,x[0],x[1],x[2]);
   assert(actual==expected&&m.confidence_pct==margin&&m.trained_blocks==1&&m.observations[actual]==1);
   assert(!memcmp(m.centre,seed.centre,sizeof(m.centre)));counts[actual]++;total++;
 }
 G1SceneLearner m=seed;
 for(unsigned n=0;n<100000;n++){
   G1SceneLearner prev=m;uint8_t x[3]={next(),next(),next()};unsigned margin,expected=oracle(&prev,x,&margin);
   unsigned actual=G1Scene_Observe(&m,x[0],x[1],x[2]);
   assert(actual==expected&&m.confidence_pct==margin&&m.trained_blocks==prev.trained_blocks+1);
   for(unsigned i=0;i<3;i++){
    unsigned count=prev.observations[i]+(i==actual&&prev.observations[i]<UINT16_MAX);
    assert(m.observations[i]==count);
    for(unsigned k=0;k<3;k++){
     int32_t old=prev.centre[i][k],diff=(int32_t)x[k]-old,step=diff/32;
     if(!step&&diff)step=diff>0?1:-1;
     int32_t wanted=old+((i==actual&&(m.trained_blocks%8u)==0)?step:0);
     assert(m.centre[i][k]==wanted&&m.centre[i][k]<=255);
    }
   }
   adapt++;
 }
 G1Scene_Init(&m);for(unsigned n=0;n<70000;n++)G1Scene_Observe(&m,65,35,55);
 assert(m.observations[0]==UINT16_MAX&&m.trained_blocks==70000);
 printf("{\"fixed_seed_feature_vectors\":%u,\"fixed_seed_cluster_counts\":[%u,%u,%u],\"adaptive_sequence_blocks\":%u,\"counter_saturation_blocks\":70000,\"host_state_bytes\":%zu,\"result\":\"PASS\"}\n",total,counts[0],counts[1],counts[2],adapt,sizeof(m));
 return 0;
}
