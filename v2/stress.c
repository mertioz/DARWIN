/* Counterfactual tests run only on a PC. No probe writes to a parent. */
#include "darwin.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static Laboratory lab;
static Island child;
static Workspace work[2],cw;
static Survey survey_end;
static uint32_t mask_for(uint32_t y,uint32_t *r) {
    uint32_t h=0;
    for (unsigned label=0;label<2;label++) {
        unsigned entries[32],n=0;
        for (unsigned j=0;j<32;j++) if (((y>>j)&1)==label) entries[n++]=j;
        for (unsigned i=0;i<4;i++) {
            unsigned k=below(r,n);
            h|=1u<<entries[k]; entries[k]=entries[--n];
        }
    }
    return h;
}
static uint8_t exchange(uint8_t j) { return j==1?4:j==4?1:j; }
static void feedback_port(Genome *g) {
    g->out=exchange(g->out);
    for (unsigned i=0;i<g->n;i++) {
        Gate *q=g->node+i;
        q->a=exchange(q->a); q->b=exchange(q->b); q->c=exchange(q->c);
    }
    for (unsigned i=0;i<DW_MEM;i++) g->next[i]=exchange(g->next[i]);
}
static unsigned accuracy(unsigned hits,unsigned n) { return n?(hits*10000u+n/2)/n:0; }
static void interaction(unsigned arm,uint32_t seed) {
    /* New objective: recall XOR hidden-polarity prediction on the same
       stream. Inputs 0..3 retain the memory interface. Pin 4 carries the
       previous label. Only pin renaming and the XOR relation are supplied. */
    const Genome *mem=&survey_end.champions[1].who.g;
    Genome adapt=survey_end.champions[3].who.g,linked;
    feedback_port(&adapt);
    Plan a=compile_plan(mem),b=compile_plan(&adapt),c={0};
    bool ok=duet(mem,1,&adapt,3,&linked);
    if (ok) { assert(genome_valid(&linked)); c=compile_plan(&linked); }
    unsigned hits[7]={0},n=0,m=0;
    uint32_t r=mix32(seed^0xa379c129u);
    for (unsigned i=0;i<64;i++) {
        uint32_t v[6][DW_BASE+DW_NODES]={{0}};
        for (unsigned j=0;j<6;j++) {
            unsigned task=j==0?1:3;
            v[j][DW_ONE]=DW_FULL;
            for (unsigned k=0;k<3;k++) v[j][5+k]=0u-((task>>k)&1u);
        }
        uint32_t state[2]={0},hidden=draw(&r),last=0;
        for (unsigned t=0;t<64;t++) {
            Frame f={0};
            for (unsigned j=0;j<4;j++) f.x[j]=draw(&r);
            if (t<2) { f.x[1]=0u-t; f.x[2]=DW_FULL; } else f.x[2]&=draw(&r);
            f.x[4]=last;
            for (unsigned k=0;k<2;k++) {
                uint32_t set=f.x[2]&(k?f.x[1]:~f.x[1]);
                state[k]=(state[k]&~set)|(set&f.x[0]);
            }
            uint32_t read=(state[1]&f.x[3])|(state[0]&~f.x[3]);
            uint32_t change=draw(&r); change&=draw(&r); change&=draw(&r);
            hidden^=change; last=hidden^f.x[0];
            uint32_t target=last^read,mask=~f.x[2];
            uint32_t x=execute(mem,&a,v[0],&f,true),y=execute(&adapt,&b,v[1],&f,true);
            if (ok) {
                uint32_t z=execute(&linked,&c,v[2],&f,true);
                assert(z==(x^y));
                hits[0]+=bits(~(z^target)&mask);
                hits[1]+=bits(~(execute(&linked,&c,v[3],&f,false)^target)&mask);
            }
            hits[2]+=bits(~(x^target)&mask); hits[3]+=bits(~(y^target)&mask);
            hits[4]+=bits(~(x^read)&mask);
            if (t) {
                hits[5]+=bits(~(y^last));
                f.x[4]=draw(&r);
                hits[6]+=bits(~(execute(&adapt,&b,v[4],&f,true)^last));
                m+=32;
            } else (void)execute(&adapt,&b,v[4],&f,true);
            n+=bits(mask);
        }
    }
    printf("D,%u,%u,%u,%u,%u,%u",seed,arm,(unsigned)ok,c.n,bits(c.uses),n);
    for (unsigned j=0;j<7;j++) printf(",%u",accuracy(hits[j],j<5?n:m));
    puts("");
}
int main(int argc,char **argv) {
    if (argc!=2) return 2;
    uint32_t seed=(uint32_t)strtoul(argv[1],NULL,0);
    lab_init(&lab,work,seed);
    for (unsigned arm=0;arm<2;arm++) {
        island_steps(lab.island+arm,work+arm,DW_EPOCH*8);
        survey(lab.island+arm,work+arm,&survey_end);
        interaction(arm,seed);
    }
    uint32_t r=mix32(seed^0x9add155bu);
    for (unsigned kind=0;kind<4;kind++) for (unsigned j=0;j<32;j++) {
        Problems p;
        uint64_t epoch=(kind==0?32u:kind==1?1025u:65537u)+(uint64_t)j*4u;
        make_problems(&p,seed,epoch);
        uint32_t y=p.table[2];
        if (kind==3) do { y=draw(&r); } while (bits(y)!=16);
        uint32_t h=mask_for(y,&r);
        printf("S,%u,%u,%u,%u,%u",seed,kind,j,y,h);
        for (unsigned arm=0;arm<2;arm++) {
            child=lab.island[arm];
            memset(&cw,0,sizeof(cw));
            prepare(&cw,seed,child.gen);
            /* No reference to hidden values within either search workspace. */
            cw.problems.table[2]=y&~h; cw.problems.held[2]=h;
            for (unsigned i=0;i<2;i++) {
                Frame *f=&cw.train[i].f[6][0];
                f->target=y&~h; f->mask=~h;
            }
            island_steps(&child,&cw,128);
            const Genome *g=arm?&child.cell[child.best[6]].who.g:&child.lib.skill[6].who.g;
            Plan plan=compile_plan(g);
            uint32_t v[DW_BASE+DW_NODES]={0};
            v[DW_ONE]=v[6]=v[7]=DW_FULL;
            uint32_t pred=execute(g,&plan,v,&cw.train[0].f[6][0],true);
            if (!arm) {
                assert(pred==child.lib.ev.prediction);
                printf(",%u",1250*bits(~(child.lib.ev.naive^y)&h));
            }
            printf(",%u",1250*bits(~(pred^y)&h));
        }
        puts("");
    }
    return 0;
}
