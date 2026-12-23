/* Binary induction on a complete five-input domain. Only the 24 labelled
   training entries enter this operator. All 70 balanced completions are
   counted as births, including the ones that lose. */
static const uint32_t axes[5]={0xaaaaaaaau,0xccccccccu,0xf0f0f0f0u,0xff00ff00u,0xffff0000u};
static unsigned dependency(uint32_t x) {
    unsigned used=0;
    for (unsigned j=0;j<5;j++) if ((x^(x>>(1u<<j)))&~axes[j]) used|=1u<<j;
    return used;
}

static uint8_t leaf(Builder *b,uint32_t x,unsigned mask) {
    uint8_t in[3]={DW_ZERO,DW_ZERO,DW_ZERO},op=0;
    unsigned n=0;
    for (unsigned j=0;j<5;j++) if (mask&(1u<<j)) in[n++]=(uint8_t)j;
    for (unsigned i=0;i<8;i++) {
        unsigned idx=0;
        for (unsigned j=0;j<n;j++) idx|=((i>>j)&1u)<<in[j];
        op|=((x>>idx)&1u)<<i;
    }
    return node(b,op,in[0],in[1],in[2]);
}

static void encode(Genome *g,uint32_t x) {
    Builder b={0};
    unsigned use=dependency(x);
    if (bits(use)<=3) b.g.out=leaf(&b,x,use);
    else {
        /* Factor a parity block or a single binary decision if possible.
           Fallback is a Shannon tree with four three-input leaves. */
        unsigned parity=0;
        for (unsigned j=0;j<5;j++)
            if (!((~(x^(x>>(1u<<j))))&~axes[j])) parity|=1u<<j;
        if (parity==use) {
            uint8_t arg[5]={0,0,0,0,DW_ZERO}; unsigned n=0;
            for (unsigned j=0;j<5;j++) if (use&(1u<<j)) arg[n++]=(uint8_t)j;
            uint8_t tap=node(&b,0x96,arg[0],arg[1],arg[2]);
            b.g.out=node(&b,(x&1u)?0x69:0x96,tap,arg[3],arg[4]);
        } else {
            bool split=false;
            for (unsigned j=0;j<5;j++) {
                uint32_t lo=x&~axes[j],hi=x&axes[j];
                lo|=lo<<(1u<<j); hi|=hi>>(1u<<j);
                unsigned l=dependency(lo),h=dependency(hi);
                if (bits(l)>3 || bits(h)>3) continue;
                uint8_t a=leaf(&b,lo,l),c=leaf(&b,hi,h);
                b.g.out=node(&b,0xd8,(uint8_t)j,c,a);
                split=true;
                break;
            }
            if (!split) {
                uint8_t pair[4];
                for (unsigned j=0;j<4;j++) pair[j]=node(&b,(uint8_t)(x>>(8*j)),0,1,2);
                for (unsigned j=0;j<2;j++) pair[j]=node(&b,0xd8,3,pair[2*j+1],pair[2*j]);
                b.g.out=node(&b,0xd8,4,pair[1],pair[0]);
            }
        }
    }
    (void)finish(&b,g);
}

static uint32_t spectrum(uint32_t x,unsigned *cost) {
    /* Histogram by degree of the absolute Walsh coefficients, invariant
       to permutations and input polarity. Not a call to the task grammar. */
    uint8_t hist[6][17]={{0}};
    unsigned mass=0,n=0;
    uint32_t parity=0;
    for (unsigned j=1;j<32;j++) {
        unsigned bit=bits((j&(~j+1u))-1u);
        parity^=axes[bit];
        unsigned d=bits(x^parity),a=d<16?16-d:d-16;
        if (a) {
            hist[bits(j^(j>>1))][a]++;
            mass+=a; n++;
        }
    }
    uint32_t key=0;
    for (unsigned i=1;i<=5;i++)
        for (unsigned j=1;j<=16;j++) if (hist[i][j]) key=mix32(key^(i<<16)^(j<<8)^hist[i][j]);
    *cost=mass*32+n;
    return key;
}

static uint32_t synthesis(const Frame *f,unsigned ix) {
    /* Lexicographic enumeration. Mask before any other operation. */
    uint32_t pred=f->target & f->mask;
    unsigned need=4,free=8;
    static const unsigned choose[8][4]={{1,0,0,0},{1,1,0,0},{1,2,1,0},{1,3,3,1},
                                        {1,4,6,4},{1,5,10,10},{1,6,15,20},{1,7,21,35}};
    for (unsigned j=0;j<32 && need;j++) if (!(f->mask&(1u<<j))) {
        unsigned count=choose[--free][need-1];
        if (ix<count) { pred|=1u<<j; need--; }
        else ix-=count;
    }
    return pred;
}

static void remember(Library *l,uint64_t epoch) {
    /* Learn from the prior-free estimator only, avoiding reinforcement
       from a prior's own predictions. Bounded heavy hitters with ageing. */
    unsigned ignored;
    uint32_t key=spectrum(l->fallback[2],&ignored);
    unsigned slot=0;
    for (unsigned j=0;j<DW_CLASSES;j++) {
        Pattern *p=&l->patterns[j];
        if (epoch%256==0) p->hits=(p->hits+1)/2;
        if (p->hits && p->key==key) slot=j;
        else if (l->patterns[slot].key!=key && p->hits<l->patterns[slot].hits) slot=j;
    }
    Pattern *p=&l->patterns[slot];
    if (!p->hits || p->key!=key) {
        if (!p->hits) l->ev.classes++;
        *p=(Pattern){l->base_id[2],key,0};
    }
    p->hits++;
    unsigned r=(unsigned)((epoch-1)%DW_RECENT);
    l->recent[r]=l->estimate[2];
    l->ids[r]=l->skill[6].who.id;
    l->ev.signatures++;
}

static void induce(Island *s,const Frame *f,unsigned task,unsigned ix,Individual *who) {
    Library *l=&s->lib;
    unsigned k=task?task-4:0, cost;
    uint32_t pred=synthesis(f,ix),key=spectrum(pred,&cost);
    unsigned confidence=0;
    uint64_t source=0;
    if (k==2 && !(l->flags&NO_PRIOR)) {
        for (unsigned j=0;j<DW_CLASSES;j++) {
            const Pattern *p=&l->patterns[j];
            if (p->hits && p->key==key) { confidence=p->hits; source=p->id; break; }
        }
        for (unsigned j=0;j<DW_RECENT;j++) if (l->ids[j] && l->recent[j]==pred) {
            confidence=65535; source=l->ids[j]; break;
        }
    }
    /* Every possible completion has exactly the same visible accuracy. */
    if (!ix || cost<l->simplicity[k]) {
        l->simplicity[k]=cost;
        l->fallback[k]=pred;
        l->base_id[k]=who->id;
    }
    encode(&who->g,pred);
    who->birth=source?RECALL:INDUCE; who->donor=source;
    if (!ix || confidence>l->prior[k] ||
        (confidence==l->prior[k] && cost<l->last[task])) {
        l->last[task]=cost;
        l->prior[k]=confidence;
        l->estimate[k]=pred;
        Cell *a=&l->skill[task];
        memset(a,0,sizeof(*a)); a->who=*who;
        Plan p=compile_plan(&who->g);
        a->who.cost=p.cost; a->who.used=p.n; a->who.registers=p.uses;
        a->train.acc[task]=10000;
        if (k==2) { l->ev.prediction=pred; l->ev.support=confidence; }
    }
    if (k==2) {
        l->ev.naive=l->fallback[2];
        if (ix==69 && l->prior[k]) l->ev.guided++;
    }
}
