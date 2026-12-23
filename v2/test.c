/* Unit tests also exercise the internal operators, without any board. */
#include "../core/evolution.c"
#include <assert.h>
#include <stdio.h>
static Laboratory lab,copy;
static Workspace w[2],cold;
static Survey sample;

static uint32_t table(const Genome *g,const Frame *f) {
    Plan p=compile_plan(g);
    uint32_t v[DW_BASE+DW_NODES]={0};
    v[DW_ONE]=DW_FULL;
    return execute(g,&p,v,f,true);
}

int main(void) {
    uint32_t r=26821;
    lab_init(&lab,w,DW_SEED);
    Frame d=w[0].train[0].f[6][0];
    for (unsigned j=0;j<50000;j++) {
        Genome g; uint32_t x=draw(&r);
        encode(&g,x);
        assert(genome_valid(&g) && table(&g,&d)==x);
    }
    puts("PASS 50000 compiler roundtrips");
    for (unsigned j=0;j<200;j++) {
        Problems p;
        make_problems(&p,r,j);
        uint32_t hidden=p.held[2],seen[70];
        d.target=p.table[2]; d.mask=~hidden;
        for (unsigned k=0;k<70;k++) {
            uint32_t pred=synthesis(&d,k);
            assert(bits(pred)==16 && !((pred^d.target)&d.mask));
            d.target^=hidden;
            assert(synthesis(&d,k)==pred);
            for (unsigned z=0;z<k;z++) assert(pred!=seen[z]);
            seen[k]=pred;
        }
    }
    puts("PASS 14000 distinct balanced hypotheses, hidden-label intervention");
    for (unsigned j=0;j<2;j++) island_steps(lab.island+j,w+j,128);
    printf("size=%u bench=%08x %08x\n",(unsigned)sizeof(lab),arm_digest(lab.island),arm_digest(lab.island+1));
    assert(arm_digest(lab.island+1)==0x538b155bu);
    /* Replace all held-out labels in training and inspect the whole island. */
    island_init(copy.island,&cold,DW_SEED,0,false);
    for (unsigned k=0;k<2;k++) for (unsigned t=0;t<7;t++) {
        if (t && t<5) continue;
        Frame *f=&cold.train[k].f[t][0];
        f->target^=~f->mask;
    }
    island_steps(copy.island,&cold,128);
    assert(!memcmp(copy.island,lab.island,sizeof(Island)));
    puts("PASS hidden intervention identical selection");
    for (unsigned j=0;j<2;j++) island_steps(lab.island+j,w+j,32640);
    assert(lab_valid(&lab));
    store_record(&lab,w);
    copy=lab; memset(&cold,0,sizeof(cold));
    island_steps(copy.island,&cold,2113);
    island_steps(lab.island,w,2113);
    assert(!memcmp(copy.island,lab.island,sizeof(Island)));
    puts("PASS cold restart across cycle and training windows");
    unsigned compiled=0;
    for (unsigned k=0;k<200;k++) {
        survey(lab.island,w,&sample);
        const Library *l=&lab.island->lib;
        Genome g;
        unsigned mask=k%2 ? 127u:15u;
        if (link_skills(l,mask,k%6,&g)) {
            compiled++;
            assert(genome_valid(&g));
            Plan p=compile_plan(&g);
            Score s=evaluate(&g,&p,audit,DW_AUDIT_BATCHES,true);
            for (unsigned i=0;i<7;i++) if (mask&(1u<<i)) assert(s.acc[i]==sample.ood[i].acc[i]);
        }
        Genome h;
        assert(duet(&l->skill[2].who.g,2,&l->skill[3].who.g,3,&h));
        assert(genome_valid(&h));
        island_steps(lab.island,w,64);
    }
    assert(compiled>=100);
    printf("PASS %u linked circuits under distribution shift, parallel register allocation\n",compiled);
    return 0;
}
