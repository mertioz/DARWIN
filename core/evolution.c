#include "darwin.h"
#include <string.h>

#define WIDTH (DW_FAMILIES*DW_BANDS)
#define NONE UINT16_MAX

static unsigned quality(const Score *q,unsigned focus) {
    if (focus<DW_TASKS) return 8u*q->acc[focus]+q->mean;
    unsigned least=10000;
    for (unsigned j=0;j<DW_TASKS;j++) if (q->acc[j]<least) least=q->acc[j];
    return 8u*q->mean+least;
}

static bool better(const Cell *a,const Cell *b,unsigned focus) {
    if (!a->who.id) return false;
    if (!b->who.id) return true;
    unsigned x=quality(&a->train,focus),y=quality(&b->train,focus);
    if (x!=y) return x>y;
    if (a->who.cost!=b->who.cost) return a->who.cost<b->who.cost;
    return a->who.g.n<b->who.g.n;
}

static void rank_best(Island *s,unsigned focus) {
    unsigned best=NONE;
    for (unsigned k=focus*WIDTH;k<(focus+1)*WIDTH;k++)
        if (s->cell[k].who.id && (best==NONE || better(s->cell+k,s->cell+best,focus))) best=k;
    s->best[focus]=(uint16_t)best;
}

static bool insert(Island *s,const Cell *c,unsigned focus) {
    unsigned band=c->who.cost<=4 ? 0u : (c->who.cost<=11 ? 1u : 2u);
    unsigned k=(focus*DW_FAMILIES+c->who.g.family)*DW_BANDS+band;
    if (!better(c,s->cell+k,focus)) return false;
    s->cell[k]=*c;
    if (s->best[focus]==NONE || better(c,s->cell+s->best[focus],focus)) s->best[focus]=(uint16_t)k;
    unsigned q=quality(&c->train,focus);
    if (q>s->record[focus]) {
        s->record[focus]=q;
        s->last_improved[focus]=s->gen;
    }
    return true;
}

static void test_birth(Island *s,Workspace *w,Individual *who,unsigned focus) {
    Plan plan=compile_plan(&who->g);
    who->cost=plan.cost; who->used=plan.n; who->registers=plan.uses;
    Cell c={0};
    c.who=*who;
    const Deck *decks=w->train;
#ifdef DW_V2
    if (!s->arm && who->birth!=FOUNDER) decks=w->augmented;
#endif
    c.train=evaluate(&who->g,&plan,decks,DW_TRAIN_BATCHES,true);
    s->births++; s->evals++;
    bool entered=insert(s,&c,focus);
    if (focus!=DW_GENERAL) entered|=insert(s,&c,DW_GENERAL);
    if (entered) {
        s->promotions++;
        if (who->donor) s->grafts++;
    }
}

static uint64_t birth_id(const Island *s,unsigned ix) {
    return (s->gen<<7)+(s->arm*64u)+ix+1u;
}

#ifdef DW_V2
static const Individual *select_parent(Island *s,unsigned focus);
static void diversify(Island *s,unsigned focus);
#include "../v2/search.inc"
#endif

static void refresh(Island *s,Workspace *w) {
    s->refreshes++;
    for (unsigned k=0;k<DW_CELLS;k++) {
        Cell *c=s->cell+k;
        if (!c->who.id) continue;
        Plan plan=compile_plan(&c->who.g);
#ifdef DW_V2
        if (!s->arm && k/WIDTH<DW_GENERAL) {
            unsigned f=k/WIDTH;
            c->train=(Score){0};
            c->train.acc[f]=single_task(&c->who.g,&plan,f,w->train,w->augmented+1);
        } else if (!s->arm) {
            c->train=evaluate(&c->who.g,&plan,w->augmented,2,true);
        } else
#endif
            c->train=evaluate(&c->who.g,&plan,w->train,DW_TRAIN_BATCHES,true);
        s->evals++;
    }
    for (unsigned f=0;f<DW_FOCI;f++) rank_best(s,f);
}

static void start_epoch(Island *s,Workspace *w) {
#ifdef DW_V2
    /* B runs the original inheriting V1 arm (only IDs differ). */
    if (s->control || !s->gen) {
#else
    if (s->arm==1 || s->control || !s->gen) {
#endif
        memset(s->cell,0,sizeof(s->cell));
        memset(s->best,0xff,sizeof(s->best));
    } else {
        for (unsigned i=0;i<DW_CELLS;i++) s->inherited+=s->cell[i].who.id!=0;
        refresh(s,w);
    }
    for (unsigned f=0;f<DW_FOCI;f++) {
        s->last_improved[f]=s->gen;
        s->record[f]=s->best[f]==NONE ? 0 : quality(&s->cell[s->best[f]].train,f);
    }
    /* Identical founders and RNG starts in both arms. */
    s->rng=epoch_seed(s->seed^0xad213ea9u,s->gen/DW_EPOCH);
    for (unsigned i=0;i<DW_FOCI*DW_FAMILIES;i++) {
        Individual who={0};
        who.id=who.root=birth_id(s,16+i);
        generate_genome(&who.g,&s->rng,i%DW_FAMILIES);
        test_birth(s,w,&who,i/DW_FAMILIES);
    }
}

void island_init(Island *s,Workspace *w,uint32_t seed,unsigned arm,bool random_only) {
    memset(s,0,sizeof(*s));
    s->seed=seed; s->arm=(uint8_t)arm; s->control=(uint8_t)random_only;
    prepare(w,seed,0);
    start_epoch(s,w);
}

static const Individual *select_parent(Island *s,unsigned focus) {
    if (below(&s->rng,10)<4) return &s->cell[s->best[focus]].who;
    unsigned k=NONE;
    for (unsigned j=0;j<3;j++) {
        unsigned i=focus*WIDTH+below(&s->rng,WIDTH);
        if (s->cell[i].who.id && (k==NONE || better(s->cell+i,s->cell+k,focus))) k=i;
    }
    return &s->cell[k==NONE ? s->best[focus] : k].who;
}

static void diversify(Island *s,unsigned focus) {
    /* Retain the leader. Clear only a subset of its competitors, then
       increase mutation radius until a new reference score is reached. */
    for (unsigned i=focus*WIDTH;i<(focus+1)*WIDTH;i++)
        if (i!=s->best[focus] && below(&s->rng,3)==0) memset(s->cell+i,0,sizeof(Cell));
    s->restarts++;
}

void island_steps(Island *s,Workspace *w,unsigned count) {
    for (unsigned step=0;step<count;step++) {
        if (s->gen%DW_REFRESH==0 || !w->valid || w->prepared!=s->gen/DW_REFRESH) {
            prepare(w,s->seed,s->gen);
#ifdef DW_V2
            if (!s->arm) curriculum(w,s->seed);
#endif
            if (s->gen && s->gen%DW_EPOCH==0) start_epoch(s,w);
            else if (s->gen && s->gen%DW_REFRESH==0) refresh(s,w);
        }
#ifdef DW_V2
        if (!s->arm) { cumulative_step(s,w); continue; }
#endif
        for (unsigned j=0;j<DW_BATCH;j++) {
            unsigned focus=(unsigned)(s->gen+j)%DW_FOCI;
            uint64_t idle=s->gen-s->last_improved[focus];
            bool stuck=idle>=1536;
            if (stuck && !(idle%1536) && !s->control) diversify(s,focus);
            Individual who={0};
            if (s->control || below(&s->rng,100)<(stuck ? 18u : 5u)) {
                who.id=who.root=birth_id(s,j);
                who.birth=IMMIGRANT;
                generate_genome(&who.g,&s->rng,below(&s->rng,DW_FAMILIES));
            } else {
                unsigned source=below(&s->rng,10)==0 ? below(&s->rng,DW_FOCI) : focus;
                const Individual *parent=select_parent(s,source);
                who=*parent;
                for (unsigned k=DW_TRAIL-1;k;k--) who.trail[k]=who.trail[k-1];
                who.trail[0]=parent->id;
                who.id=birth_id(s,j);
                const Individual *donor=NULL;
                if (below(&s->rng,8)==0) donor=select_parent(s,below(&s->rng,DW_FOCI));
                bool burst=stuck && below(&s->rng,3)==0;
                vary(&who,donor,&s->rng,burst);
            }
            test_birth(s,w,&who,focus);
        }
        s->gen++;
    }
}

static uint32_t phenotype(const Genome *g,const Deck *deck,unsigned tasks) {
    Plan p=compile_plan(g);
    uint32_t digest=0;
    for (unsigned j=0;j<tasks;j++) {
        uint32_t v[DW_BASE+DW_NODES]={0};
        v[DW_ONE]=DW_FULL;
        for (unsigned k=0;k<3;k++) v[5+k]=0u-((j>>k)&1u);
        for (unsigned t=0;t<deck->len[j];t++) {
            const Frame *f=&deck->f[j][t];
            digest=mix32(digest^(execute(g,&p,v,f,true)&f->mask));
        }
    }
    return digest;
}

/* Called only on the coordinator, while both islands are stopped. This is
   read-only with regard to the evolutionary state and the search PRNG. */
static Deck audit[DW_AUDIT_BATCHES];
void survey(const Island *s,Workspace *w,Survey *m) {
    uint32_t seen[DW_CELLS];
    memset(m,0,sizeof(*m));
    prepare(w,s->seed,s->gen ? s->gen-1 : 0);
    m->epoch=w->problems.epoch;
    m->generation=s->gen; m->evals=s->evals; m->promotions=s->promotions;
    m->grafts=s->grafts; m->inherited=s->inherited;
    m->restarts=s->restarts; m->stale=s->gen-s->last_improved[DW_GENERAL];
    m->table=w->problems.table[2]; m->held=w->problems.held[2];
    for (unsigned i=0;i<DW_CELLS;i++) {
        const Individual *who=&s->cell[i].who;
        if (!who->id) continue;
        m->families[who->g.family]++; m->filled++;
        uint32_t sig=phenotype(&who->g,w->train,DW_TASKS);
        unsigned j=0;
        while (j<m->unique && seen[j]!=sig) j++;
        if (j==m->unique) seen[m->unique++]=sig;
    }
    for (unsigned f=0;f<DW_FOCI;f++) m->champions[f]=s->cell[s->best[f]];
#ifdef DW_V2
    if (!s->arm) export_skills(s,w,m);
#endif
    audit_leaders(m,s->seed);
}

void audit_leaders(Survey *m,uint32_t seed) {
    uint32_t r=epoch_seed(seed^0x39d80bddu,m->generation);
    Problems problems;
    make_problems(&problems,seed,m->epoch);
    m->audit_seed=r;
    for (unsigned test=0;test<2;test++) {
        for (unsigned j=0;j<DW_AUDIT_BATCHES;j++)
            make_deck(audit+j,&problems,draw(&r),test!=0);
        for (unsigned f=0;f<DW_FOCI;f++) {
            const Genome *g=&m->champions[f].who.g;
            Plan plan=compile_plan(g);
            Score q=evaluate(g,&plan,audit,DW_AUDIT_BATCHES,true);
            if (test) {
                m->ood[f]=q;
                Score z=evaluate(g,&plan,audit,DW_AUDIT_BATCHES,false);
                m->no_memory[f]=f==DW_GENERAL ? z.mean : z.acc[f];
            } else m->iid[f]=q;
        }
    }
}

void upgrade_audits(Laboratory *lab) {
    if (lab->reserved==2) return;
    for (unsigned i=0;i<DW_RECORDS;i++) {
        Record *r=lab->records+i;
        if (r->serial)
            for (unsigned k=0;k<DW_ARM;k++) audit_leaders(r->arm+k,lab->seed);
    }
    lab->reserved=2;
}

/* Secondary, non-selective test. All cycles see the same independent probe
   sequences. Exclude the rotating table from the cross-cycle criterion. */
bool confirm_leader(const Record *r,unsigned arm,uint32_t seed,Proof *p) {
    if (!r->serial || arm>=DW_ARM || !r->arm[arm].generation ||
        r->arm[arm].generation%DW_EPOCH) return false;
    const Individual *q=&r->arm[arm].champions[DW_GENERAL].who;
    memset(p,0,sizeof(*p));
    p->serial=r->serial;
    p->id=q->id;
    p->crc=checksum(&q->g,sizeof(q->g));
    Plan plan=compile_plan(&q->g);
    Problems problems;
    make_problems(&problems,seed,0);
    uint32_t x=mix32(seed^0x57c48a11u);
    unsigned sum[6]={0},total=0;
    for (unsigned b=0;b<4;b++) {
        for (unsigned j=0;j<DW_AUDIT_BATCHES;j++)
            make_deck(audit+j,&problems,draw(&x),true);
        if (b<2) p->behavior[b]=phenotype(&q->g,audit,6);
        Score result=evaluate(&q->g,&plan,audit,DW_AUDIT_BATCHES,true);
        unsigned block=0;
        for (unsigned j=0;j<6;j++) {
            sum[j]+=result.acc[j]; block+=result.acc[j];
        }
        p->rounds[b]=(uint16_t)((block+3)/6);
        total+=block;
    }
    for (unsigned i=0;i<6;i++) p->tasks[i]=(uint16_t)((sum[i]+2)/4);
    p->mean=(uint16_t)((total+12)/24);
    return true;
}

void lab_init(Laboratory *lab,Workspace *work,uint32_t seed) {
    memset(lab,0,sizeof(*lab));
    lab->version=DW_VERSION; lab->seed=seed; lab->reserved=2;
    for (unsigned k=0;k<DW_ARM;k++) island_init(lab->island+k,work+k,seed,k,false);
}

bool milestone(uint64_t gen) {
    uint32_t j=(uint32_t)(gen%DW_EPOCH);
    return j==0 || j==1 || j==128 || j==1024 || j==8192;
}

void store_record(Laboratory *lab,Workspace *work) {
    Record *record=&lab->records[lab->serial%DW_RECORDS];
    record->serial=++lab->serial;
    for (unsigned k=0;k<DW_ARM;k++) survey(lab->island+k,work+k,record->arm+k);
}

static bool valid_cell(const Cell *c) {
    if (!c->who.id || !genome_valid(&c->who.g) || c->who.birth>=N_BIRTH ||
        c->train.mean>10000) return false;
    for (unsigned i=0;i<DW_TASKS;i++) if (c->train.acc[i]>10000) return false;
    return true;
}

bool lab_valid(const Laboratory *lab) {
    if (lab->version!=DW_VERSION || lab->paused>1 || lab->island[0].gen!=lab->island[1].gen) return false;
    for (unsigned a=0;a<DW_ARM;a++) {
        const Island *s=lab->island+a;
        if (s->arm!=a || s->seed!=lab->seed || s->control || s->gen>=(UINT64_MAX>>7)) return false;
        for (unsigned j=0;j<DW_FOCI;j++)
            if (s->best[j]>=DW_CELLS || s->best[j]/WIDTH!=j || !s->cell[s->best[j]].who.id ||
                s->last_improved[j]>s->gen) return false;
        for (unsigned i=0;i<DW_CELLS;i++)
            if (s->cell[i].who.id && !valid_cell(&s->cell[i])) return false;
#ifdef DW_V2
        if (s->lib.flags || s->lib.ev.classes>DW_CLASSES) return false;
        for (unsigned i=0;i<DW_TASKS;i++)
            if (s->lib.skill[i].who.id && !valid_cell(&s->lib.skill[i])) return false;
#endif
    }
    for (unsigned j=0;j<DW_RECORDS;j++) {
        const Record *r=lab->records+j;
        if (!r->serial) continue;
        if (r->serial>lab->serial || (r->serial-1)%DW_RECORDS!=j) return false;
        for (unsigned k=0;k<DW_ARM;k++)
            for (unsigned f=0;f<DW_FOCI;f++)
                if (!valid_cell(&r->arm[k].champions[f])) return false;
    }
    return true;
}
