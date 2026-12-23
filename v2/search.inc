#include "compose.inc"
#include "induce.inc"

/* Extra training regimes. No frame or seed of either test deck is used.
   Random rewards, labels and ties are rebuilt at the new decision times. */
static void delay(Deck *deck,unsigned gap) {
    unsigned count=0; uint32_t l=0,r=0;
    for (unsigned j=0;j<deck->len[4];j++) {
        Frame *f=&deck->f[4][j]; unsigned k=j%gap;
        f->x[3]=k==0 ? DW_FULL:0;
        f->x[4]=k+1==gap ? DW_FULL:0;
        if (!k) { l=f->x[0]; r=f->x[1]; }
        uint32_t diff=l^r;
        f->target=(diff&(r^f->x[2]))|(~diff&f->x[1]);
        f->mask=f->x[4]&(diff|(f->x[0]^f->x[1]));
        count+=bits(f->mask);
    }
    deck->count[4]=(uint16_t)count;
}

static void curriculum(Workspace *w,uint32_t seed) {
    if (!w->anchored || w->anchor_seed!=seed) {
        uint32_t r=mix32(seed^0xb7e0643bu);
        Problems p;
        make_problems(&p,seed,0);
        for (unsigned i=0;i<2;i++) make_deck(w->anchors+i,&p,draw(&r),false);
        delay(w->anchors+1,6);
        w->anchored=true; w->anchor_seed=seed; w->window=UINT64_MAX;
    }
    if (w->window!=w->prepared) {
        memcpy(w->augmented,w->train,sizeof(w->augmented));
        delay(w->augmented+1,3);
        w->window=w->prepared;
    }
}

static DW_HOT uint16_t single_task(const Genome *g,const Plan *p,unsigned f,const Deck *a,const Deck *b) {
    unsigned wrong=0;
    for (unsigned j=0;j<2;j++) {
        const Deck *d=j?b:a;
        uint32_t v[DW_BASE+DW_NODES]={0};
        v[DW_ONE]=DW_FULL;
        for (unsigned i=0;i<3;i++) v[5+i]=0u-((f>>i)&1u);
        for (unsigned t=0;t<d->len[f];t++) {
            const Frame *x=&d->f[f][t];
            wrong+=bits((execute(g,p,v,x,true)^x->target)&x->mask);
        }
    }
    unsigned total=a->count[f]+b->count[f];
    return total?(uint16_t)(((total-wrong)*10000u+total/2)/total):0;
}

/* Evolve a bank of conditional writes. The mask, data, address, output
   function and number of live slots are sampled, never read from a label.
   Standard graph mutations can subsequently change every wire. */
static void gated(Genome *out,uint32_t *r,uint64_t gen) {
    Builder b={0};
    unsigned level=gen>=3072?4u:1u+(unsigned)gen/1024u;
    unsigned n=1+below(r,level);
    uint8_t en=(uint8_t)below(r,5),addr=(uint8_t)below(r,5);
    bool split=below(r,2)!=0;
    uint8_t data=(uint8_t)below(r,5);
    for (unsigned j=0;j<n;j++) {
        uint8_t use=split?node(&b,(j&1)?0x88:0x22,en,addr,DW_ZERO):en;
        uint8_t x=below(r,2)?data:(uint8_t)below(r,5);
        b.g.next[j]=node(&b,0xd8,use,x,(uint8_t)(DW_REG+j));
    }
    uint8_t x=(uint8_t)below(r,5),y=(uint8_t)below(r,5);
    uint8_t z=n>1?DW_REG+1:y;
    switch (below(r,5)) {
    case 0: b.g.out=DW_REG; break;
    case 1: b.g.out=node(&b,0x96,DW_REG,x,z); break;
    case 2: b.g.out=node(&b,0xd8,x,z,DW_REG); break;
    case 3: b.g.out=node(&b,(uint8_t)draw(r),x,DW_REG,z); break;
    default: {
        uint8_t op=(uint8_t)draw(r);
        uint8_t a=node(&b,op,DW_REG,z,x);
        b.g.out=node(&b,(uint8_t)draw(r),a,x,y);
    }}
    (void)finish(&b,out);
}

static void certify(Island *s,Workspace *w,unsigned f) {
    Library *l=&s->lib;
    const Cell *leader=&s->cell[s->best[f]];
    Cell *a=&l->skill[f];
    if (a->who.id && leader->who.id==l->last[f]) return;
    l->last[f]=leader->who.id;
    Plan p=compile_plan(&leader->who.g);
    unsigned q=single_task(&leader->who.g,&p,f,w->anchors,w->anchors+1);
    s->evals++; l->ev.checks++;
    if (!a->who.id || (l->flags&NO_VAULT) || q>l->ev.anchor[f] ||
        (q==l->ev.anchor[f] && leader->who.cost<a->who.cost)) {
        *a=*leader;
        l->ev.anchor[f]=(uint16_t)q;
        l->ev.writes++;
    }
}

static void export_skills(const Island *s,const Workspace *w,Survey *m) {
    const Library *l=&s->lib;
    for (unsigned f=0;f<DW_TASKS;f++) {
        if (l->skill[f].who.id) m->champions[f]=l->skill[f];
        Cell *a=m->champions+f;
        Plan p=compile_plan(&a->who.g);
        a->train=evaluate(&a->who.g,&p,w->train,2,true);
    }
    m->evidence=l->ev;
    unsigned k=s->best[DW_GENERAL]%WIDTH;
    if (l->linked[k]==m->champions[DW_GENERAL].who.id) {
        for (unsigned i=0;i<DW_TASKS;i++) {
            m->evidence.source[i]=l->sources[k][i];
            if (l->sources[k][i]) m->evidence.mask|=1u<<i;
        }
    }
    Cell *a=m->champions+DW_GENERAL;
    Plan p=compile_plan(&a->who.g);
    a->train=evaluate(&a->who.g,&p,w->train,2,true);
}

static bool compose(Individual *who,Island *s,unsigned mask,unsigned order) {
    if (!link_skills(&s->lib,mask,order,&who->g)) return false;
    who->birth=COMPOSE;
    unsigned n=0;
    for (unsigned i=0;i<DW_TASKS;i++) if (mask&(1u<<i)) {
        uint64_t id=s->lib.skill[i].who.id;
        if (!n) who->root=id;
        else if (n==1) who->donor=id;
        n++;
    }
    return true;
}

static DW_HOT void cumulative_step(Island *s,Workspace *w) {
    Library *l=&s->lib;
    uint32_t phase=(uint32_t)(s->gen%DW_EPOCH);
    if (!phase && s->gen) remember(l,s->gen/DW_EPOCH);
    curriculum(w,s->seed);
    for (unsigned j=0;j<DW_BATCH;j++) {
        unsigned f=(unsigned)(s->gen+j)%DW_FOCI;
        Individual q={0};
        q.id=q.root=birth_id(s,j);
        uint32_t *r=&s->rng;
        bool table=f==6 || f==0 || f==5;
        if (table && phase<70 && (f==6 || s->gen<DW_EPOCH)) {
            induce(s,&w->train[0].f[f][0],f,phase,&q);
        } else {
            if (table) f=1+below(r,4);
            uint64_t idle=s->gen-s->last_improved[f];
            bool stuck=idle>=1536;
            if (stuck && !(idle%1536) && (unsigned)(s->gen+j)%DW_FOCI==f) diversify(s,f);
            unsigned roll=below(r,100);
            unsigned mask=127;
            bool linked=false;
            if (f==DW_GENERAL && !(l->flags&NO_LINK) && (phase==70 || !(phase%16))) {
                unsigned order=below(r,6);
                if (!link_skills(l,mask,order,&q.g)) {
                    /* A fixed memory budget can force one or two omissions. */
                    mask&=~(1u<<below(r,DW_TASKS));
                    if (below(r,3)==0) mask&=~(1u<<below(r,DW_TASKS));
                }
                linked=compose(&q,s,mask,order);
                if (linked) l->ev.links++;
            }
            if (!linked && f!=DW_GENERAL && !(l->flags&NO_LATCH) && roll<12) {
                gated(&q.g,r,s->gen); q.birth=LATCH;
            } else if (!linked && roll>=(stuck?86u:96u)) {
                generate_genome(&q.g,r,below(r,DW_FAMILIES)); q.birth=IMMIGRANT;
            } else if (!linked) {
                const Individual *p;
                if (f!=DW_GENERAL && l->skill[f].who.id && !(l->flags&NO_VAULT) && below(r,4)==0) {
                    p=&l->skill[f].who; l->ev.visits++;
                } else p=select_parent(s,f);
                q=*p;
                for (unsigned i=DW_TRAIL-1;i;i--) q.trail[i]=q.trail[i-1];
                q.trail[0]=p->id; q.id=birth_id(s,j);
                const Individual *donor=NULL;
                if (!below(r,8)) {
                    unsigned other=below(r,DW_TASKS);
                    if (l->skill[other].who.id) donor=&l->skill[other].who;
                }
                vary(&q,donor,r,stuck && below(r,3)==0);
            }
            if (f==DW_GENERAL) {
                test_birth(s,w,&q,f);
                unsigned k=q.g.family*DW_BANDS+(q.cost<=4?0u:q.cost<=11?1u:2u);
                if (linked && s->cell[DW_GENERAL*WIDTH+k].who.id==q.id) {
                    l->linked[k]=q.id;
                    for (unsigned i=0;i<DW_TASKS;i++)
                        l->sources[k][i]=(mask&(1u<<i))?l->skill[i].who.id:0;
                }
                if (linked) l->ev.imports+=bits(mask);
                continue;
            }
        }
        Plan p=compile_plan(&q.g);
        q.cost=p.cost; q.used=p.n; q.registers=p.uses;
        Cell c={0}; c.who=q;
        c.train.acc[f]=single_task(&q.g,&p,f,w->train,w->augmented+1);
        s->births++; s->evals++;
        if (insert(s,&c,f)) {
            s->promotions++;
            if (q.birth==GRAFT) s->grafts++;
        }
    }
    if (!(s->gen%32) || (s->gen+1)%DW_REFRESH==0)
        for (unsigned f=1;f<=4;f++) certify(s,w,f);
    s->gen++;
}
