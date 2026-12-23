/* Native reference using the exact same fixed-width engine as the Pico. */
#include "darwin.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static Laboratory lab;
static Workspace work[DW_ARM];
static void output(const char *data,size_t n) { fwrite(data,1,n,stdout); }
static void sample(void) {
    store_record(&lab,work);
    write_record(&lab.records[(lab.serial-1)%DW_RECORDS],output);
}
static unsigned long long number(const char *s) {
    char *end;
    unsigned long long n=strtoull(s,&end,0);
    if (!*s || *end) { fprintf(stderr,"Bad number: %s\n",s); exit(2); }
    return n;
}
static void load(const char *path) {
    FILE *f=fopen(path,"rb");
    Header h;
    if (!f || fread(&h,sizeof(h),1,f)!=1 || fread(&lab,sizeof(lab),1,f)!=1 ||
        fgetc(f)!=EOF || !snapshot_valid(&h,&lab)) {
        fprintf(stderr,"Snapshot invalid\n");
        exit(3);
    }
    fclose(f);
    upgrade_audits(&lab);
    fprintf(stderr,"Snapshot OK seq=%llu gen=%llu crc=%08x\n",(unsigned long long)lab.checkpoint,
            (unsigned long long)lab.island[0].gen,(unsigned)h.crc);
}

int main(int argc,char **argv) {
    if (argc<3) {
        fprintf(stderr,"lab run|random seed [generations]\nlab resume file [generations]\nlab verify file\n");
        return 2;
    }
    uint64_t count=argc>=4 ? number(argv[3]) : 0;
    if (!strcmp(argv[1],"catalog")) {
        uint64_t first=number(argv[2]);
        for (uint64_t q=0;q<count;q++) {
            Problems p;
            make_problems(&p,DW_SEED,first+q);
            printf("%llu,%u,%08x,%08x\n",(unsigned long long)p.epoch,challenge_depth(p.epoch),
                   (unsigned)p.table[2],(unsigned)p.held[2]);
        }
        return 0;
    }
    clock_t start=clock();
    if (!strcmp(argv[1],"resume") || !strcmp(argv[1],"verify")) {
        load(argv[2]);
        if (!strcmp(argv[1],"verify")) return 0;
    } else {
        if (strcmp(argv[1],"run") && strcmp(argv[1],"random")) return 2;
        uint32_t seed=(uint32_t)number(argv[2]);
        lab_init(&lab,work,seed);
#ifdef DW_V2
        if (argc>4) lab.island[0].lib.flags=(uint32_t)number(argv[4]);
#endif
        if (!strcmp(argv[1],"random")) {
            /* Cold-start evolution on arm B, uniform proposals on arm A. */
            lab.island[0].control=1;
        }
        sample();
    }
    for (uint64_t k=0;k<count;k++) {
        for (unsigned a=0;a<2;a++) island_steps(lab.island+a,work+a,1);
        if (milestone(lab.island[0].gen) || k+1==count) sample();
    }
    fprintf(stderr,"gen=%llu seconds=%.3f digest A=%08x B=%08x\n",
            (unsigned long long)lab.island[0].gen,(double)(clock()-start)/CLOCKS_PER_SEC,
            (unsigned)arm_digest(lab.island),(unsigned)arm_digest(lab.island+1));
    return 0;
}
