#include "darwin.h"
#include <stdarg.h>
#include <stdio.h>
#include <string.h>

/* The only emitter is the coordinator. No external string is ever a format. */
static void emit(Writer out,const char *format,...) {
    char buf[384];
    va_list ap;
    va_start(ap,format);
    int n=vsnprintf(buf,sizeof(buf),format,ap);
    va_end(ap);
    if (n>0 && n<(int)sizeof(buf)) out(buf,(size_t)n);
}
#define U(v) ((unsigned long long)(v))
#define L(v) ((unsigned)(v))
static void write_score(Writer out,const Score *score) {
    emit(out,"[%u,%u,%u,%u,%u,%u,%u,%u]",L(score->acc[0]),L(score->acc[1]),L(score->acc[2]),
         L(score->acc[3]),L(score->acc[4]),L(score->acc[5]),L(score->acc[6]),L(score->mean));
}
void write_cell(const Cell *cell,Writer out) {
    const Individual *q=&cell->who;
    static const char digits[]="0123456789abcdef";
    char hex[2*sizeof(Genome)+1];
    unsigned bytes=7u+4u*q->g.n;
    const uint8_t *raw=(const uint8_t*)&q->g;
    for (unsigned i=0;i<bytes;i++) {
        hex[2*i]=digits[raw[i]>>4]; hex[2*i+1]=digits[raw[i]&15u];
    }
    hex[bytes*2]=0;
    emit(out,"{\"id\":%llu,\"root\":%llu,\"donor\":%llu,\"trail\":[%llu,%llu,%llu,%llu,%llu],"
         "\"birth\":%u,\"cost\":%u,\"used\":%u,\"reg\":%u,\"g\":\"",
         U(q->id),U(q->root),U(q->donor),U(q->trail[0]),U(q->trail[1]),U(q->trail[2]),U(q->trail[3]),
         U(q->trail[4]),L(q->birth),L(q->cost),L(q->used),L(q->registers));
    out(hex,bytes*2);
    emit(out,"\",\"train\":");
    write_score(out,&cell->train);
    emit(out,"}");
}

static void write_survey(Writer out,const Survey *s) {
    emit(out,"{\"epoch\":%llu,\"gen\":%llu,\"evals\":%llu,\"promotions\":%llu,"
         "\"restarts\":%llu,\"stale\":%llu,\"grafts\":%llu,\"inherited\":%llu,",
         U(s->epoch),U(s->generation),U(s->evals),U(s->promotions),U(s->restarts),U(s->stale),
         U(s->grafts),U(s->inherited));
#ifdef DW_V2
    const Evidence *e=&s->evidence;
    emit(out,"\"evidence\":{\"checks\":%llu,\"writes\":%llu,\"links\":%llu,\"imports\":%llu,"
         "\"guided\":%llu,\"signatures\":%llu,\"visits\":%llu,\"prediction\":%u,\"naive\":%u,"
         "\"support\":%u,\"classes\":%u,\"mask\":%u,",U(e->checks),U(e->writes),U(e->links),U(e->imports),
         U(e->guided),U(e->signatures),U(e->visits),L(e->prediction),L(e->naive),L(e->support),L(e->classes),L(e->mask));
    emit(out,"\"source\":[%llu,%llu,%llu,%llu,%llu,%llu,%llu],\"anchor\":[%u,%u,%u,%u,%u,%u]},",
         U(e->source[0]),U(e->source[1]),U(e->source[2]),U(e->source[3]),U(e->source[4]),U(e->source[5]),U(e->source[6]),
         L(e->anchor[0]),L(e->anchor[1]),L(e->anchor[2]),L(e->anchor[3]),L(e->anchor[4]),L(e->anchor[5]));
#endif
    emit(out,"\"table\":%u,\"held\":%u,\"families\":[%u,%u,%u,%u],\"unique\":%u,"
         "\"filled\":%u,\"audit_seed\":%u,\"leaders\":[",
         L(s->table),L(s->held),L(s->families[0]),L(s->families[1]),L(s->families[2]),
         L(s->families[3]),L(s->unique),L(s->filled),L(s->audit_seed));
    for (unsigned f=0;f<DW_FOCI;f++) {
        if (f) emit(out,",");
        emit(out,"{\"cell\":"); write_cell(s->champions+f,out);
        emit(out,",\"iid\":"); write_score(out,s->iid+f);
        emit(out,",\"ood\":"); write_score(out,s->ood+f);
        emit(out,",\"no_memory\":%u}",L(s->no_memory[f]));
    }
    emit(out,"]}");
}
void write_record(const Record *record,Writer out) {
    emit(out,"{\"type\":\"record\",\"serial\":%llu,\"arms\":[",U(record->serial));
    write_survey(out,record->arm);
    emit(out,",");
    write_survey(out,record->arm+1);
    emit(out,"]}\n");
}
void write_status(const Laboratory *lab,const Hardware *hw,Writer out) {
    uint64_t gen=lab->island[0].gen;
#ifdef DW_V2
    emit(out,"{\"firmware\":\"2.0.0\",\"engine_us\":[%llu,%llu],",U(hw->engine_us[0]),U(hw->engine_us[1]));
#else
    emit(out,"{\"firmware\":\"1.4.0\",");
#endif
    emit(out,"\"audit_revision\":2,\"depth_budget\":%u,"
         "\"led\":%u,\"led_checks\":%u,\"led_errors\":%u,",
         challenge_depth(gen ? (gen-1)/DW_EPOCH : 0),L(hw->led_on),L(hw->led_checks),L(hw->led_errors));
    emit(out,"\"catalog_crc\":%u,\"catalog_us\":%u,",L(hw->catalog_crc),L(hw->catalog_us));
    const Sound *a=&hw->audio;
    emit(out,"\"audio\":{\"serial\":%llu,\"busy\":%u,\"done\":%u,\"errors\":%u,\"ms\":%u,"
         "\"cycles\":%u,\"div256\":%u,\"elapsed_us\":%u,",U(a->serial),L(a->busy),
         L(a->done),L(a->errors),L(a->ms),L(a->cycles),L(a->div256),L(a->elapsed_us));
    emit(out,"\"duty\":%u,\"requested\":%u,\"tones\":%u,\"interval_us\":%u,\"stops\":%u},",
         L(a->duty),L(a->requested),L(a->tones),L(a->interval_us),L(a->stops));
    emit(out,"\"type\":\"status\",\"version\":%u,\"seed\":%u,\"serial\":%llu,\"gen\":%llu,"
         "\"period\":%u,\"capacity\":%u,\"paused\":%u,\"boots\":%u,\"faults\":%u,",
         L(lab->version),L(lab->seed),U(lab->serial),U(lab->island[0].gen),DW_EPOCH,DW_RECORDS,
         L(lab->paused),L(lab->boots),L(lab->failures));
    emit(out,"\"uptime_ms\":%llu,\"boot_ms\":%llu,\"active_us\":%llu,\"seq\":%llu,"
         "\"age_ms\":%llu,\"slot\":%u,\"valid_slots\":%u,\"crc\":%u,\"state_bytes\":%u,",
         U(hw->uptime_ms),U(hw->boot_ms),U(hw->active_us),U(hw->flash_sequence),U(hw->save_age_ms),
         L(hw->flash_slot),L(hw->valid_slots),L(hw->flash_crc),L(sizeof(*lab)));
    emit(out,"\"sys_hz\":%u,\"watchdog\":%u,\"save_errors\":%u,\"program_bytes\":%u,"
         "\"ram_static\":%u,\"bench_crc\":[%u,%u],\"bench_us\":%u,\"bench_evals\":%u,",
         L(hw->sys_hz),L(hw->watchdog),L(hw->flash_failures),L(hw->program_bytes),L(hw->ram_static),
         L(hw->bench_crc[0]),L(hw->bench_crc[1]),L(hw->bench_us),L(hw->bench_evals));
    emit(out,"\"busy_us\":[%u,%u],\"wall_us\":%u,\"rx_errors\":%u,\"boot_reason\":%u,"
         "\"stack_used\":[%u,%u],\"arms\":[",L(hw->busy_us[0]),L(hw->busy_us[1]),L(hw->wall_us),
         L(hw->uart_errors),L(hw->boot_reason),L(hw->stack_used[0]),L(hw->stack_used[1]));
    for (unsigned k=0;k<DW_ARM;k++) {
        const Island *s=&lab->island[k];
        if (k) emit(out,",");
        emit(out,"{\"births\":%llu,\"evals\":%llu,\"promotions\":%llu,\"refreshes\":%llu,"
             "\"restarts\":%llu,\"grafts\":%llu,\"inherited\":%llu,\"stale\":%llu,\"train\":",
             U(s->births),U(s->evals),U(s->promotions),U(s->refreshes),U(s->restarts),
             U(s->grafts),U(s->inherited),U(s->gen-s->last_improved[DW_GENERAL]));
        write_score(out,&s->cell[s->best[DW_GENERAL]].train);
        emit(out,"}");
    }
    emit(out,"]}\n");
}

void write_proof(const Proof *p,unsigned arm,Writer out) {
    emit(out,"{\"type\":\"proof\",\"serial\":%llu,\"arm\":%u,\"id\":%llu,\"crc\":%u,"
         "\"behavior\":[%u,%u],\"us\":%u,\"mean\":%u,\"rounds\":[%u,%u,%u,%u],",
         U(p->serial),arm,U(p->id),L(p->crc),L(p->behavior[0]),L(p->behavior[1]),L(p->us),L(p->mean),
         L(p->rounds[0]),L(p->rounds[1]),L(p->rounds[2]),L(p->rounds[3]));
    emit(out,"\"tasks\":[%u,%u,%u,%u,%u,%u]}\n",L(p->tasks[0]),L(p->tasks[1]),L(p->tasks[2]),
         L(p->tasks[3]),L(p->tasks[4]),L(p->tasks[5]));
}

void write_audit(const Survey *m,Writer out) {
    emit(out,"{\"type\":\"audit\",\"gen\":%llu,\"seed\":%u,\"results\":[",U(m->generation),L(m->audit_seed));
    for (unsigned j=0;j<DW_FOCI;j++) {
        if (j) emit(out,",");
        emit(out,"{\"crc\":%u,\"iid\":",L(checksum(&m->champions[j].who.g,sizeof(Genome))));
        write_score(out,m->iid+j);
        emit(out,",\"ood\":");
        write_score(out,m->ood+j);
        emit(out,",\"no_memory\":%u}",L(m->no_memory[j]));
    }
    emit(out,"]}\n");
}
