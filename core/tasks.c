#include "darwin.h"
#include <string.h>

/* Disjoint, stratified 24/8 splits of the five-bit domains. The same
   function always gets the same withheld assignments, even if revisited. */
static uint32_t heldout(uint32_t table) {
    uint32_t seed=mix32(table^0x7f4a7c15u), mask=0;
    for (unsigned label=0;label<2;label++) {
        unsigned ix[32],n=0;
        for (unsigned i=0;i<32;i++) if (((table>>i)&1u)==label) ix[n++]=i;
        for (unsigned i=0;i<4;i++) {
            unsigned k=below(&seed,n);
            mask|=1u<<ix[k]; ix[k]=ix[--n];
        }
    }
    return mask;
}

/* Keep the initial experiment stable. Every fourth later cycle still uses
   the original grammar as a longitudinal comparison. Remaining challenges
   compose controlled reversible bit flips. Each full five-bit map is a
   permutation, so each output coordinate has exactly 16 ones. */
unsigned challenge_depth(uint64_t epoch) {
    if (epoch<1024 || epoch%4==0) return 0;
    return epoch<4096 ? 8u : epoch<16384 ? 16u : epoch<65536 ? 24u : 36u;
}

static uint32_t extended(const uint32_t *col,uint32_t *r,unsigned n) {
    uint32_t v[5];
    memcpy(v,col,sizeof(v));
    for (unsigned j=0;j<n;j++) {
        unsigned dest=j+1==n ? 0u : below(r,5);
        unsigned a=(dest+1+below(r,4))%5;
        unsigned b=below(r,3);
        unsigned low=a<dest?a:dest,high=a<dest?dest:a;
        if (b>=low) b++;
        if (b>=high) b++;
        uint32_t x=v[a]^(0u-below(r,2));
        uint32_t y=v[b]^(0u-below(r,2));
        v[dest]^=below(r,4) ? (x&y) : x;
    }
    return v[0];
}

static bool uses_all(uint32_t truth,const uint32_t *col) {
    for (unsigned j=0;j<5;j++)
        if (!((truth^(truth>>(1u<<j)))&~col[j])) return false;
    return true;
}

void make_problems(Problems *p,uint32_t seed,uint64_t epoch) {
    static const uint32_t col[5]={0xaaaaaaaau,0xccccccccu,0xf0f0f0f0u,0xff00ff00u,0xffff0000u};
    uint32_t r=epoch_seed(seed^0xa11ca7e5u,epoch);
    p->epoch=epoch;
    p->table[0]=(col[4]&(col[0]^col[1]))|(~col[4]&(col[2]^col[3]));
    p->table[1]=col[0]^col[1]^col[2]^col[3]^col[4];
    /* Each challenge is balanced by construction. Permutations, input
       polarities and the two subfunctions are unknown to the candidate. */
    do {
        uint32_t x[5];
        for (unsigned i=0;i<5;i++) {
            unsigned j=below(&r,i+1);
            if (j<i) x[i]=x[j];
            x[j]=col[i]^(0u-below(&r,2));
        }
        uint32_t u,v;
        switch (below(&r,4)) {
        case 0: u=x[0]&x[1]; v=x[2]|x[3]; break;
        case 1: u=x[0]^x[1]; v=x[2]^x[3]; break;
        case 2: u=(x[0]&x[1])^x[2]; v=(x[2]|x[3])^x[1]; break;
        default: u=(x[0]^x[1])^x[2]; v=(x[1]^x[2])^x[3]; break;
        }
        p->table[2]=(x[4]&u)|(~x[4]&v);
    } while (p->table[2]==p->table[0] || p->table[2]==p->table[1]);
    unsigned depth=challenge_depth(epoch);
    if (depth) {
        uint32_t aug=epoch_seed(seed^0x2a78310bu,epoch);
        for (unsigned attempt=0;attempt<24;attempt++) {
            uint32_t candidate=extended(col,&aug,depth);
            if (candidate!=p->table[0] && candidate!=p->table[1] && uses_all(candidate,col)) {
                p->table[2]=candidate;
                break;
            }
        }
    }
    for (unsigned i=0;i<3;i++) p->held[i]=heldout(p->table[i]);
}

static void fill_table(Deck *deck,unsigned task,uint32_t table,uint32_t hidden,bool ood) {
    Frame *f=&deck->f[task][0];
    deck->len[task]=1;
    for (unsigned j=0;j<5;j++)
        for (unsigned i=0;i<32;i++) f->x[j]|=((i>>j)&1u)<<i;
    f->target=table;
    f->mask=ood ? hidden : ~hidden;
}

uint32_t catalog_digest(uint32_t seed) {
    /* A fixed boot probe of all curricula, without advancing the experiment. */
    static const uint32_t starts[5]={0,1024,4096,16384,65536};
    uint32_t z=0;
    for (unsigned stage=0;stage<5;stage++) {
        for (unsigned j=0;j<64;j++) {
            Problems problems;
            make_problems(&problems,seed,starts[stage]+j);
            z=mix32(z^problems.table[2]);
            z=mix32(z^problems.held[2]);
        }
    }
    return z;
}

void make_deck(Deck *deck,const Problems *p,uint32_t seed,bool ood) {
    memset(deck,0,sizeof(*deck));
    uint32_t r=seed;
    unsigned n=ood ? DW_TIME_MAX : DW_TIME;
    for (unsigned j=1;j<=4;j++) deck->len[j]=(uint8_t)n;
    fill_table(deck,0,p->table[0],p->held[0],ood);
    fill_table(deck,5,p->table[1],p->held[1],ood);
    fill_table(deck,6,p->table[2],p->held[2],ood);
    uint32_t mem[2]={0},feedback=0;
    uint32_t last=draw(&r);
    uint32_t now=draw(&r);
    uint32_t hidden=draw(&r);
    uint32_t left=0,right=0;
    for (unsigned t=0;t<n;t++) {
        for (unsigned task=1;task<=4;task++) {
            Frame *f=&deck->f[task][t];
            for (unsigned j=0;j<5;j++) f->x[j]=draw(&r);
            f->mask=DW_FULL;
        }
        /* Selective write and recall. Only reads after initialization count. */
        Frame *m=&deck->f[1][t];
        if (t<2) { m->x[1]=0u-t; m->x[2]=DW_FULL; }
        else {
            m->x[2]&=draw(&r);
            if (ood) { m->x[2]&=draw(&r); m->x[2]&=draw(&r); }
        }
        for (unsigned k=0;k<2;k++) {
            uint32_t set=m->x[2]&(k ? m->x[1] : ~m->x[1]);
            mem[k]=(mem[k]&~set)|(m->x[0]&set);
        }
        m->target=(m->x[3]&mem[1])|(~m->x[3]&mem[0]);
        m->mask=~m->x[2];

        /* Predict a controlled recurrence. No next observation is an input. */
        Frame *f=&deck->f[2][t];
        f->x[0]=now;
        if (ood) f->x[1]|=draw(&r);
        f->target=last^(now&f->x[1]);
        if (!t) f->mask=0;
        last=now; now=f->target;

        /* Infer a hidden polarity from the previous prediction's true label.
           Switches are independent per episode and not signalled in advance. */
        Frame *a=&deck->f[3][t];
        if (t) {
            uint32_t change=draw(&r); change&=draw(&r);
            if (!ood) { change&=draw(&r); change&=draw(&r); }
            hidden^=change;
        }
        a->x[1]=feedback;
        a->target=a->x[0]^hidden;
        feedback=a->target;
        if (!t) a->mask=0;

        /* A two-edge route. Preview terminal prizes, then choose the branch
           maximizing immediate + 2 * terminal after a possible edge swap.
           The longer test inserts two irrelevant observations. Ties excluded. */
        Frame *b=&deck->f[4][t];
        unsigned span=ood ? 4u : 2u, phase=t%span;
        b->x[3]=phase==0 ? DW_FULL : 0;
        b->x[4]=phase==span-1 ? DW_FULL : 0;
        if (phase==0) { left=b->x[0]; right=b->x[1]; }
        if (phase==span-1) {
            uint32_t gap=left^right;
            b->target=(gap&(right^b->x[2]))|(~gap&b->x[1]);
            b->mask=gap|(b->x[0]^b->x[1]);
        } else b->mask=0;
    }
    for (unsigned task=0;task<DW_TASKS;task++)
        for (unsigned t=0;t<deck->len[task];t++)
            deck->count[task]=(uint16_t)(deck->count[task]+bits(deck->f[task][t].mask));
}

void prepare(Workspace *w,uint32_t seed,uint64_t generation) {
    uint64_t window=generation/DW_REFRESH;
    if (w->valid && w->prepared==window && w->seed==seed) return;
    make_problems(&w->problems,seed,generation/DW_EPOCH);
    uint32_t r=epoch_seed(seed^0x4bad881du,window);
    for (unsigned i=0;i<DW_TRAIN_BATCHES;i++) make_deck(&w->train[i],&w->problems,draw(&r),false);
    w->seed=seed; w->prepared=window; w->valid=true;
}
