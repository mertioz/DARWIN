#include "darwin.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static Laboratory lab, copy;
static Workspace w[DW_ARM],again;

static uint32_t scalar(const Genome *g,const Frame *f,unsigned *mem,unsigned lane,unsigned task) {
    unsigned v[DW_BASE+DW_NODES]={0};
    for (unsigned i=0;i<5;i++) v[i]=(f->x[i]>>lane)&1u;
    for (unsigned i=0;i<3;i++) v[5+i]=(task>>i)&1u;
    v[DW_ONE]=1;
    for (unsigned i=0;i<DW_MEM;i++) v[DW_REG+i]=g->family ? mem[i] : 0;
    for (unsigned i=0;i<g->n;i++) {
        Gate k=g->node[i];
        v[DW_BASE+i]=(k.op>>(v[k.a]+2*v[k.b]+4*v[k.c]))&1;
    }
    for (unsigned i=0;i<DW_MEM;i++) mem[i]=v[g->next[i]];
    return v[g->out];
}

static void test_vm(void) {
    for (unsigned op=0;op<256;op++)
        assert(gate((uint8_t)op,0xaaaaaaaau,0xccccccccu,0xf0f0f0f0u)==op*0x01010101u);
    uint32_t r=654321;
    Problems p;
    make_problems(&p,r,0);
    Deck deck;
    make_deck(&deck,&p,r,true);
    Individual x={0},y={0};
    for (unsigned i=0;i<20000;i++) {
        if (i%10==0) generate_genome(&x.g,&r,(i/10)%4);
        generate_genome(&y.g,&r,i%4);
        vary(&x,i%3 ? NULL : &y,&r,i%4==0);
        assert(genome_valid(&x.g));
        Plan plan=compile_plan(&x.g);
        uint32_t v[DW_BASE+DW_NODES]={0};
        unsigned mem[DW_MEM]={0};
        unsigned task=1+below(&r,4),lane=below(&r,32);
        v[DW_ONE]=DW_FULL;
        for (unsigned j=0;j<3;j++) v[5+j]=0u-((task>>j)&1u);
        for (unsigned j=0;j<DW_TIME_MAX;j++) {
            const Frame *f=&deck.f[task][j];
            uint32_t word=execute(&x.g,&plan,v,f,true);
            assert(((word>>lane)&1u)==scalar(&x.g,f,mem,lane,task));
        }
    }
    x.g.out=255;
    assert(!genome_valid(&x.g));
    puts("PASS all 256 LUTs and 640000 scalar/bit-sliced steps");
}

static void test_tasks(void) {
    Problems p;
    Deck a,b;
    for (unsigned i=0;i<2000;i++) {
        make_problems(&p,DW_SEED,i);
        make_deck(&a,&p,i,false);
        make_deck(&b,&p,i^6543,true);
        for (unsigned k=0;k<3;k++) {
            assert(bits(p.table[k])==16);
            assert(bits(p.held[k])==8 && bits(p.held[k]&p.table[k])==4);
            unsigned t=k ? k+4 : 0;
            assert(!(a.f[t][0].mask&b.f[t][0].mask));
            assert(a.count[t]==24 && b.count[t]==8);
        }
        for (unsigned j=1;j<=4;j++) {
            assert(a.count[j] && b.count[j]);
            for (unsigned t=0;t<DW_TIME-1;t++) {
                assert(a.f[2][t].target==a.f[2][t+1].x[0]);
                assert(a.f[3][t].target==a.f[3][t+1].x[1]);
            }
        }
        for (unsigned t=3;t<DW_TIME_MAX;t+=4) {
            Frame *f=b.f[4]+t,*preview=f-3;
            for (unsigned l=0;l<32;l++) {
                unsigned swap=(f->x[2]>>l)&1u;
                unsigned left=((f->x[0]>>l)&1u)+2*((preview->x[swap]>>l)&1u);
                unsigned right=((f->x[1]>>l)&1u)+2*((preview->x[!swap]>>l)&1u);
                assert(((f->mask>>l)&1u)==(left!=right));
                if (left!=right) assert(((f->target>>l)&1u)==(right>left));
            }
        }
    }
    puts("PASS 2000 curricula, disjoint splits, temporal alignment and route oracle");
}

static void test_state(void) {
    lab_init(&lab,w,DW_SEED);
    assert(lab_valid(&lab));
    for (unsigned j=0;j<2;j++) island_steps(lab.island+j,w+j,128);
    uint32_t digest=arm_digest(&lab.island[0]);
    assert(digest==0x538b155bu);
    assert(digest==arm_digest(&lab.island[1]));
    printf("128 generations digest %08x evals %llu\n",digest,(unsigned long long)lab.island[0].evals*2);
    copy=lab;
    store_record(&lab,w);
    assert(!memcmp(copy.island,lab.island,sizeof(lab.island)));
    assert(lab_valid(&lab));
    lab.checkpoint=1;
    Header h=make_header(&lab);
    assert(snapshot_valid(&h,&lab));
    copy=lab;
    for (unsigned i=0;i<sizeof(lab);i+=997) {
        ((uint8_t*)&copy)[i]^=1;
        assert(!snapshot_valid(&h,&copy));
        ((uint8_t*)&copy)[i]^=1;
    }
    h.sequence++;
    assert(!snapshot_valid(&h,&copy));
    h=make_header(&lab);
    copy.island[0].best[1]=65535;
    h=make_header(&copy);
    assert(!snapshot_valid(&h,&copy));
    copy=lab;
    island_steps(lab.island,w,1049);
    island_steps(copy.island,&again,1049);
    assert(arm_digest(lab.island)==arm_digest(copy.island));
    assert(checksum("123456789",9)==0xcbf43926u);
    puts("PASS CRC-32, invalid state rejection and deterministic resume across a refresh");
}

static void test_audit(void) {
    /* Compare every individual against independently allocated batches.
       Interleave a different confirmation stream to detect stale samples. */
    static Deck ref[DW_AUDIT_BATCHES];
    static Survey m,n;
    Proof proof;
    lab_init(&lab,w,DW_SEED);
    island_steps(lab.island,w,128);
    survey(lab.island,w,&m);
    uint32_t seed=m.audit_seed;
    for (unsigned regime=0;regime<2;regime++) {
        for (unsigned j=0;j<DW_AUDIT_BATCHES;j++)
            make_deck(ref+j,&w[0].problems,draw(&seed),regime!=0);
        for (unsigned i=0;i<DW_FOCI;i++) {
            const Genome *g=&m.champions[i].who.g;
            Plan p=compile_plan(g);
            Score q=evaluate(g,&p,ref,DW_AUDIT_BATCHES,true);
            assert(!memcmp(&q,regime ? m.ood+i : m.iid+i,sizeof(q)));
            if (regime) {
                for (unsigned k=0;k<DW_TASKS;k++) if (!k || k>=5) assert(q.acc[k]%1250==0);
            } else {
                for (unsigned k=0;k<DW_TASKS;k++) if (!k || k>=5) assert(q.acc[k]==m.champions[i].train.acc[k]);
            }
        }
    }
    lab.records[0].serial=1;
    lab.records[0].arm[0]=m;
    lab.records[0].arm[0].generation=DW_EPOCH;
    assert(confirm_leader(lab.records,0,DW_SEED,&proof));
    survey(lab.island,w,&n);
    assert(!memcmp(m.ood,n.ood,sizeof(m.ood)) && !memcmp(m.iid,n.iid,sizeof(m.iid)));
    puts("PASS all independent audit batches, disjoint static scores and proof isolation");
}
int main(void) {
    printf("Catalog 320 problems: %08x\n",catalog_digest(DW_SEED));
    printf("Genome %zu Individual %zu Island %zu Record %zu Laboratory %zu Workspace %zu Deck %zu\n",
           sizeof(Genome),sizeof(Individual),sizeof(Island),sizeof(Record),sizeof(Laboratory),sizeof(Workspace),sizeof(Deck));
    test_vm(); test_tasks(); test_state(); test_audit();
    return 0;
}
