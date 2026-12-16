/* PC-only controlled replay. Variant source generated from the actual
   election procedure by ablations.py. Production source is left untouched. */
#include "darwin.h"
#include <stdio.h>
#include <stdlib.h>

unsigned research_switches=0;
static Island island;
static Workspace work;
static Record obs;

static void output(const char *s,size_t n) { fwrite(s,1,n,stdout); }
int main(int argc,char **argv) {
    if (argc!=3) return 2;
    uint32_t seed=(uint32_t)strtoul(argv[1],0,10);
    research_switches=(unsigned)strtoul(argv[2],0,10);
    island_init(&island,&work,seed,0,false);
    island_steps(&island,&work,DW_EPOCH);
    survey(&island,&work,obs.arm);
    obs.serial=6;
    obs.arm[1]=obs.arm[0];
    write_record(&obs,output);
    return 0;
}
