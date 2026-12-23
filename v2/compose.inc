/* Link a bounded DAG. A specialised module receives its original task bits
   as constants, not those of the caller. The linker cannot see any target. */
typedef struct { Genome g; bool overflow; } Builder;
static uint8_t node(Builder *b,uint8_t op,uint8_t x,uint8_t y,uint8_t z) {
    uint8_t a[3]={x,y,z};
    for (unsigned j=0;j<3;j++) {
        unsigned mask=1u<<j;
        uint8_t low=j==0?0x55:j==1?0x33:0x0f;
        if (a[j]==DW_ZERO || a[j]==DW_ONE) {
            uint8_t v=(a[j]==DW_ONE ? (op>>mask) : op)&low;
            op=(uint8_t)(v|(v<<mask));
        }
        if (!((op^(op>>mask))&low)) a[j]=DW_ZERO;
    }
    if (op==0 || op==255) return op?DW_ONE:DW_ZERO;
    if (op==0xaa || op==0xcc || op==0xf0) return a[op==0xaa?0:op==0xcc?1:2];
    if (op==0xd8 && a[1]==a[2]) return a[1];
    Gate q={op,a[0],a[1],a[2]};
    for (unsigned i=0;i<b->g.n;i++)
        if (!memcmp(&b->g.node[i],&q,sizeof(q))) return (uint8_t)(DW_BASE+i);
    if (b->g.n==DW_NODES) { b->overflow=true; return DW_ZERO; }
    b->g.node[b->g.n]=q;
    return (uint8_t)(DW_BASE+b->g.n++);
}

static bool finish(Builder *b,Genome *out) {
    if (b->overflow) return false;
    b->g.family=3;
    if (!b->g.n) b->g.node[b->g.n++]=(Gate){0,0,0,0};
    *out=b->g;
    return true;
}

static uint8_t import_graph(Builder *b,const Genome *g,unsigned task,unsigned offset,uint8_t (*ports)[8],
                            uint8_t *next,unsigned *used) {
    Plan p=compile_plan(g);
    uint8_t names[DW_BASE+DW_NODES]={0};
    for (unsigned i=0;i<DW_REG;i++) names[i]=(uint8_t)i;
    for (unsigned i=0;i<3;i++) names[5+i]=(uint8_t)(DW_ZERO+((task>>i)&1));
    for (unsigned j=0;j<DW_MEM;j++) {
        names[DW_REG+j]=DW_ZERO;
        if (!(p.uses&(1u<<j))) continue;
        unsigned slot=offset;
        if (ports) {
            unsigned rank=0;
            for (unsigned k=0;k<DW_MEM;k++) if (!(*used&(1u<<k))) {
                unsigned value=1;
                for (unsigned t=0;t<task;t++) if (ports[k+1][t]!=255) {
                    if (g->next[j]<5 && ports[k+1][t]==g->next[j]) { value=3; break; }
                    value=0;
                }
                if (!rank || value+1>rank) { slot=k; rank=value+1; }
            }
        } else offset++;
        if (slot>=DW_MEM) { b->overflow=true; return DW_ZERO; }
        names[DW_REG+j]=(uint8_t)(DW_REG+slot);
        *used|=1u<<slot;
    }
    for (unsigned i=0;i<p.n;i++) {
        unsigned k=p.index[i]; Gate q=g->node[k];
        names[DW_BASE+k]=node(b,q.op,names[q.a],names[q.b],names[q.c]);
    }
    for (unsigned j=0;j<DW_MEM;j++) if (p.uses&(1u<<j)) {
        unsigned k=names[DW_REG+j]-DW_REG;
        next[k]=names[g->next[j]];
        *used|=1u<<k;
    }
    return names[g->out];
}

/* Two simultaneous skills for a new relation task. Registers must be disjoint.
   This combinator is prescribed, the two argument programs are learned. */
bool duet(const Genome *first,unsigned left,const Genome *second,unsigned right,Genome *result) {
    Builder b={0}; unsigned used=0;
    uint8_t x=import_graph(&b,first,left,0,NULL,b.g.next,&used);
    uint8_t y=import_graph(&b,second,right,bits(used),NULL,b.g.next,&used);
    b.g.out=node(&b,0x66,x,y,DW_ZERO);
    return finish(&b,result);
}

/* Share storage across mutually exclusive tasks. Unspecified leaves are
   don't-cares. Folding them away often pays for another specialist. */
static uint8_t dispatch(Builder *b,uint8_t wires[8],const uint8_t *order) {
    unsigned active=0xff;
    for (unsigned k=0;k<3;k++) {
        unsigned pin=order[k];
        if (pin>=3) { b->overflow=true; return DW_ZERO; }
        unsigned bit=1u<<pin;
        for (unsigned i=0;i+bit<8;i++) if (!(i&bit) && (active&(1u<<i))) {
            uint8_t h=wires[i+bit],l=wires[i];
            wires[i]=h==255?l:l==255?h:node(b,0xd8,(uint8_t)(5+pin),h,l);
            active&=~(1u<<(i+bit));
        }
    }
    return wires[0]==255 ? DW_ZERO : wires[0];
}

static bool link_skills(const Library *lib,unsigned mask,unsigned perm,Genome *out) {
    static const uint8_t orders[6][3]={{0,1,2},{1,0,2},{1,2,0},{2,1,0},{0,2,1},{2,0,1}};
    Builder b={0};
    uint8_t ports[5][8]; memset(ports,255,sizeof(ports));
    for (unsigned t=0;t<DW_TASKS;t++) if (mask&(1u<<t)) {
        const Individual *q=&lib->skill[t].who;
        if (!q->id) return false;
        uint8_t next[DW_MEM]={0}; unsigned used=0;
        ports[0][t]=import_graph(&b,&q->g,t,0,ports,next,&used);
        if (b.overflow) return false;
        for (unsigned k=0;k<DW_MEM;k++) if (used&(1u<<k)) ports[k+1][t]=next[k];
    }
    b.g.out=dispatch(&b,ports[0],orders[perm]);
    for (unsigned k=0;k<DW_MEM;k++) b.g.next[k]=dispatch(&b,ports[k+1],orders[perm]);
    return finish(&b,out);
}
