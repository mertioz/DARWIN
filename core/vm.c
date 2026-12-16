#include "darwin.h"
#include <string.h>

/* A gate is its truth table. Bit i is the output for i = a + 2b + 4c.
   The 32 positions in each word are independent episodes, never neighbours. */
static const uint8_t boolean_ops[] = {0x88,0xee,0x66,0x55,0x99,0x22,0xd8,0x77,0x11};
static const uint8_t threshold_ops[] = {0xe8,0xd4,0xb2,0x8e,0x88,0xee,0x55,0x77,0x11};

static bool allowed(unsigned family, uint8_t op) {
    if (family==3) return true;
    const uint8_t *set=family==2 ? threshold_ops : boolean_ops;
    for (unsigned i=0;i<sizeof(boolean_ops);i++) if (op==set[i]) return true;
    return false;
}

static uint8_t choose_op(unsigned family, uint32_t *r) {
    if (family==3 && below(r,3)) return (uint8_t)draw(r);
    return (family==2 ? threshold_ops : boolean_ops)[below(r,sizeof(boolean_ops))];
}

bool genome_valid(const Genome *g) {
    if (g->family>=DW_FAMILIES || g->n<1 || g->n>DW_NODES ||
        g->out>=DW_BASE+g->n) return false;
    for (unsigned j=0;j<DW_MEM;j++)
        if (g->next[j]>=DW_BASE+g->n) return false;
    for (unsigned i=0;i<g->n;i++) {
        const Gate *q=&g->node[i];
        if (!allowed(g->family,q->op) || q->a>=DW_BASE+i ||
            q->b>=DW_BASE+i || q->c>=DW_BASE+i) return false;
    }
    return true;
}

Plan compile_plan(const Genome *g) {
    Plan p={0};
    uint64_t need=UINT64_C(1)<<g->out;
    unsigned expanded=0;
    for (;;) {
        for (int i=(int)g->n-1;i>=0;i--) {
            if (!(need & (UINT64_C(1)<<(DW_BASE+i))) || (p.live & (1u<<i))) continue;
            const Gate *q=&g->node[i];
            p.live |= 1u<<i;
            if ((q->op^(q->op>>1))&0x55) need|=UINT64_C(1)<<q->a;
            if ((q->op^(q->op>>2))&0x33) need|=UINT64_C(1)<<q->b;
            if ((q->op^(q->op>>4))&0x0f) need|=UINT64_C(1)<<q->c;
        }
        unsigned regs=g->family ? (unsigned)(need>>DW_REG)&15u : 0;
        if (expanded==regs) break;
        for (unsigned j=0;j<DW_MEM;j++)
            if (regs & (1u<<j)) need|=UINT64_C(1)<<g->next[j];
        expanded=regs;
    }
    p.uses=(uint8_t)expanded;
    for (unsigned i=0;i<g->n;i++)
        if (p.live & (1u<<i)) p.index[p.n++]=(uint8_t)i;
    p.cost=(uint8_t)(p.n+bits(p.uses));
    return p;
}

static inline uint32_t majority(uint32_t a, uint32_t b, uint32_t c) {
    return (a&b)|((a^b)&c);
}

static inline uint32_t lut(uint8_t op, uint32_t a, uint32_t b, uint32_t c) {
    switch (op) {
    case 0x88: return a&b;
    case 0x66: return a^b;
    case 0xee: return a|b;
    case 0x55: return ~a;
    case 0x99: return ~(a^b);
    case 0x22: return a&~b;
    case 0x77: return ~(a&b);
    case 0x11: return ~(a|b);
    case 0xd8: return (a&b)|(~a&c);
    case 0xe8: return majority(a,b,c);
    case 0xd4: return majority(~a,b,c);
    case 0xb2: return majority(a,~b,c);
    case 0x8e: return majority(a,b,~c);
    default: {
        uint32_t x=(a & (0u-((op>>1)&1u))) | (~a & (0u-(op&1u)));
        uint32_t y=(a & (0u-((op>>3)&1u))) | (~a & (0u-((op>>2)&1u)));
        uint32_t z=(a & (0u-((op>>5)&1u))) | (~a & (0u-((op>>4)&1u)));
        uint32_t w=(a & (0u-((op>>7)&1u))) | (~a & (0u-((op>>6)&1u)));
        return (~c & ((~b&x)|(b&y))) | (c & ((~b&z)|(b&w)));
    }}
}

uint32_t gate(uint8_t op,uint32_t a,uint32_t b,uint32_t c) {
    return lut(op,a,b,c);
}

uint32_t execute(const Genome *g, const Plan *p, uint32_t *v, const Frame *f, bool memory) {
    for (unsigned i=0;i<5;i++) v[i]=f->x[i];
    for (unsigned j=0;j<p->n;j++) {
        unsigned i=p->index[j];
        const Gate *q=&g->node[i];
        v[DW_BASE+i]=lut(q->op,v[q->a],v[q->b],v[q->c]);
    }
    uint32_t answer=v[g->out];
    if (memory && p->uses) {
        uint32_t next[DW_MEM];
        for (unsigned i=0;i<DW_MEM;i++) next[i]=v[g->next[i]];
        for (unsigned i=0;i<DW_MEM;i++) v[DW_REG+i]=next[i];
    }
    return answer;
}

Score evaluate(const Genome *g,const Plan *p,const Deck *decks,unsigned n,bool memory) {
    Score score={0};
    unsigned sum=0;
    for (unsigned task=0;task<DW_TASKS;task++) {
        unsigned wrong=0, total=0;
        for (unsigned d=0;d<n;d++) {
            uint32_t v[DW_BASE+DW_NODES]={0};
            v[DW_ONE]=DW_FULL;
            for (unsigned i=0;i<3;i++) v[5+i]=0u-((task>>i)&1u);
            const Deck *deck=decks+d;
            for (unsigned t=0;t<deck->len[task];t++) {
                const Frame *f=deck->f[task]+t;
                uint32_t answer=execute(g,p,v,f,memory);
                wrong+=bits((answer^f->target)&f->mask);
            }
            total+=deck->count[task];
        }
        score.acc[task]=total ? (uint16_t)(((total-wrong)*10000u+total/2)/total) : 0;
        sum+=score.acc[task];
    }
    score.mean=(uint16_t)((sum+DW_TASKS/2)/DW_TASKS);
    return score;
}

static uint8_t source(uint32_t *r,unsigned n,unsigned family) {
    unsigned roll=below(r,100);
    if (roll<38) return (uint8_t)below(r,5);
    if (roll<55 && family) return (uint8_t)(DW_REG+below(r,DW_MEM));
    if (roll<68 || !n) return (uint8_t)below(r,family?DW_BASE:DW_REG);
    return (uint8_t)(DW_BASE+below(r,n));
}

static void append_gate(Genome *g,uint32_t *r) {
    unsigned i=g->n++;
    Gate *node=&g->node[i];
    node->op=choose_op(g->family,r);
    node->a=source(r,i,g->family);
    node->b=source(r,i,g->family);
    node->c=source(r,i,g->family);
}

void generate_genome(Genome *g,uint32_t *r,unsigned family) {
    memset(g,0,sizeof(*g));
    g->family=(uint8_t)family;
    unsigned n=3+below(r,DW_NODES-2);
    while (g->n<n) append_gate(g,r);
    g->out=(uint8_t)(DW_BASE+g->n-1);
    for (unsigned i=0;i<DW_MEM;i++) g->next[i]=source(r,n,family);
}

static void repair(Genome *g,uint32_t *r) {
    if (g->out>=DW_BASE+g->n) g->out=source(r,g->n,g->family);
    for (unsigned i=0;i<DW_MEM;i++)
        if (g->next[i]>=DW_BASE+g->n) g->next[i]=source(r,g->n,g->family);
    for (unsigned i=0;i<g->n;i++)
        if (!allowed(g->family,g->node[i].op)) g->node[i].op=choose_op(g->family,r);
}

/* Compact the reachable donor subgraph and remap all its internal wires.
   Imported gates are interpreted by the same bounded VM, never by the CPU. */
static bool graft(Genome *g,const Genome *d,uint32_t *r) {
    Plan p=compile_plan(d);
    if (!p.n || g->n+p.n>DW_NODES) return false;
    uint8_t remap[DW_BASE+DW_NODES]={0};
    for (unsigned i=0;i<DW_BASE;i++) remap[i]=(uint8_t)i;
    for (unsigned i=0;i<p.n;i++) {
        unsigned k=p.index[i];
        Gate q=d->node[k];
        if (!allowed(g->family,q.op)) g->family=3;
        q.a=remap[q.a]; q.b=remap[q.b]; q.c=remap[q.c];
        remap[DW_BASE+k]=(uint8_t)(DW_BASE+g->n);
        g->node[g->n++]=q;
    }
    uint8_t tap=remap[d->out];
    if (below(r,3)==0) {
        for (unsigned j=0;j<DW_MEM;j++) if (p.uses&(1u<<j)) g->next[j]=remap[d->next[j]];
    }
    if (g->n<DW_NODES && below(r,4)) {
        Gate link={0xd8,(uint8_t)(5+below(r,3)),g->out,tap};
        if (below(r,2)) { link.b=tap; link.c=g->out; }
        if (g->family==2) link.op=0xe8;
        g->out=(uint8_t)(DW_BASE+g->n);
        g->node[g->n++]=link;
    } else if (g->family && below(r,2)) g->next[below(r,DW_MEM)]=tap;
    else g->out=tap;
    return true;
}

static uint8_t mutate_one(Genome *g,uint32_t *r) {
    Plan p=compile_plan(g);
    unsigned i=p.n && below(r,5) ? p.index[below(r,p.n)] : below(r,g->n);
    unsigned roll=below(r,100);
    if (roll<30) {
        Gate *q=&g->node[i];
        unsigned pin=below(r,3);
        uint8_t tap=source(r,i,g->family);
        if (!pin) q->a=tap; else if (pin==1) q->b=tap; else q->c=tap;
        return REWIRE;
    }
    if (roll<48) {
        Gate *q=&g->node[i];
        if (g->family==3 && below(r,2)) q->op^=(uint8_t)(1u<<below(r,8));
        else q->op=choose_op(g->family,r);
        return OPERATOR;
    }
    if (roll<64 && g->n<DW_NODES) {
        unsigned k=g->n;
        append_gate(g,r);
        g->node[k].a=g->out;
        if (g->family && below(r,4)==0) g->next[below(r,DW_MEM)]=(uint8_t)(DW_BASE+k);
        else g->out=(uint8_t)(DW_BASE+k);
        return GROW;
    }
    if (roll<72 && g->n>1) {
        memset(&g->node[--g->n],0,sizeof(Gate));
        repair(g,r);
        return SHRINK;
    }
    if (roll<77) {
        g->family=(uint8_t)((g->family+1+below(r,3))%DW_FAMILIES);
        repair(g,r);
        return SWITCH;
    }
    if (g->family && below(r,3)) {
        /* Specify PRNG order on both sides of the assignment. */
        uint8_t tap=source(r,g->n,g->family);
        unsigned slot=below(r,DW_MEM);
        g->next[slot]=tap;
    } else g->out=source(r,g->n,g->family);
    return OUTPUT;
}

void vary(Individual *child,const Individual *donor,uint32_t *r,bool burst) {
    child->donor=0;
    if (donor && graft(&child->g,&donor->g,r)) {
        child->birth=GRAFT; child->donor=donor->id;
        return;
    }
    unsigned n=burst ? 3+below(r,5) : 1+(below(r,4)==0);
    for (unsigned j=0;j<n;j++) child->birth=mutate_one(&child->g,r);
    if (burst) child->birth=BURST;
}
