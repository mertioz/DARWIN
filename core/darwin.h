#ifndef DARWIN_H
#define DARWIN_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Every constant affecting persisted state is covered by VERSION. No pointers
   or allocator state are persisted. Both supported ABIs are little endian. */
#ifdef DW_V2
#define DW_VERSION 0x00020000u
#else
#define DW_VERSION 0x00010001u
#endif
#define DW_SEED 0x6d31ac47u
#define DW_NODES 28
#define DW_MEM 4
#define DW_INPUTS 8
#define DW_BASE (DW_INPUTS+2+DW_MEM)
#define DW_ZERO 8
#define DW_ONE 9
#define DW_REG 10
#define DW_FAMILIES 4
#define DW_TASKS 7
#define DW_FOCI (DW_TASKS+1)
#define DW_GENERAL DW_TASKS
#define DW_BANDS 3
#define DW_CELLS (DW_FOCI * DW_FAMILIES * DW_BANDS)
#define DW_TRAIN_BATCHES 2
#define DW_AUDIT_BATCHES 8
#define DW_EPOCH 32768u
#define DW_REFRESH 1024u
#define DW_BATCH 8u
#define DW_TIME 12
#define DW_TIME_MAX 32
#define DW_TRAIL 5
#define DW_RECORDS 12
#define DW_ARM 2
#define DW_SLOT_BYTES (128u*1024u)
#define DW_MAGIC 0x44575231u
#define DW_FULL 0xffffffffu

typedef struct { uint8_t op, a, b, c; } Gate;
typedef struct {
    uint8_t family, n, out, next[DW_MEM];
    Gate node[DW_NODES];
} Genome;
typedef struct {
    uint32_t live;
    uint8_t uses, cost, n, index[DW_NODES];
} Plan;
typedef struct {
    uint32_t x[5], target, mask;
} Frame;
typedef struct {
    Frame f[DW_TASKS][DW_TIME_MAX];
    uint16_t count[DW_TASKS];
    uint8_t len[DW_TASKS];
} Deck;
typedef struct {
    uint32_t table[3], held[3];
    uint64_t epoch;
} Problems;
typedef struct {
    uint16_t acc[DW_TASKS], mean;
} Score;
/* Mutations are data only. id and parents identify actual evaluated births. */
enum Birth { FOUNDER, IMMIGRANT, REWIRE, OPERATOR, GROW, SHRINK, OUTPUT, SWITCH, GRAFT, BURST,
#ifdef DW_V2
             INDUCE, RECALL, COMPOSE, LATCH,
#endif
             N_BIRTH };
typedef struct {
    uint64_t id, root, donor, trail[DW_TRAIL];
    Genome g;
    uint8_t birth, cost, used, registers;
} Individual;
typedef struct { Individual who; Score train; } Cell;
#ifdef DW_V2
#include "../v2/library.h"
#endif
typedef struct {
    Cell cell[DW_CELLS];
    uint64_t gen, births, evals, promotions, refreshes, restarts, grafts, inherited;
    uint64_t last_improved[DW_FOCI];
    uint32_t record[DW_FOCI], rng, seed;
    uint16_t best[DW_FOCI];
    uint8_t arm, control;
#ifdef DW_V2
    Library lib;
#endif
} Island;
typedef struct {
    uint64_t epoch, generation, evals, promotions, restarts, stale, grafts, inherited;
    uint32_t table, held, families[DW_FAMILIES], unique, filled, audit_seed;
    Cell champions[DW_FOCI];
    Score iid[DW_FOCI], ood[DW_FOCI];
    uint16_t no_memory[DW_FOCI];
#ifdef DW_V2
    Evidence evidence;
#endif
} Survey;
typedef struct {
    uint64_t serial;
    Survey arm[DW_ARM];
} Record;
typedef struct {
    uint32_t version, seed;
    uint64_t serial, checkpoint, uptime_ms, active_us;
    uint32_t boots, failures, paused, reserved;
    Island island[DW_ARM];
    Record records[DW_RECORDS];
} Laboratory;
typedef struct {
    Problems problems;
    Deck train[DW_TRAIN_BATCHES];
    uint64_t prepared;
    uint32_t seed;
    bool valid;
#ifdef DW_V2
    Deck anchors[2], augmented[2];
    uint64_t window;
    uint32_t anchor_seed;
    bool anchored;
#endif
} Workspace;
typedef struct {
    uint32_t magic, version, size, crc;
    uint64_t sequence, generation;
    uint32_t header_crc;
    uint8_t pad[220];
} Header;
typedef struct {
    uint64_t serial;
    uint32_t div256, ms, busy, elapsed_us, cycles, done, errors;
    uint32_t duty, requested, tones, interval_us, stops;
} Sound;
typedef struct {
    uint64_t serial, id;
    uint32_t crc, behavior[2], us;
    uint16_t mean, rounds[4], tasks[6];
} Proof;
typedef struct {
    uint64_t uptime_ms, boot_ms, active_us, save_age_ms, flash_sequence;
    uint32_t sys_hz, watchdog, flash_failures, program_bytes, ram_static;
    uint32_t bench_crc[DW_ARM], bench_us, bench_evals, busy_us[DW_ARM], wall_us;
    uint32_t flash_slot, valid_slots, flash_crc, uart_errors, boot_reason;
    uint32_t stack_used[DW_ARM];
#ifdef DW_V2
    uint64_t engine_us[DW_ARM];
#endif
    uint32_t led_on, led_checks, led_errors, catalog_crc, catalog_us;
    Sound audio;
} Hardware;

_Static_assert(sizeof(Genome)==119,"Portable genome encoding");
_Static_assert(sizeof(Header)==256,"One header page");
_Static_assert(sizeof(Laboratory)+512u<=DW_SLOT_BYTES,"Flash slot overflow");

static inline uint32_t mix32(uint32_t x) {
    x ^= x >> 16; x *= 0x7feb352du; x ^= x >> 15;
    x *= 0x846ca68bu; return x ^ (x >> 16);
}
static inline uint32_t draw(uint32_t *r) {
    *r+=0x9e3779b9u;
    return mix32(*r);
}
static inline unsigned below(uint32_t *r, unsigned n) {
    return (unsigned)(((uint64_t)draw(r)*n)>>32);
}
static inline uint32_t epoch_seed(uint32_t seed, uint64_t epoch) {
    return mix32(seed ^ mix32((uint32_t)epoch) ^ mix32((uint32_t)(epoch>>32)+47u));
}
static inline unsigned bits(uint32_t x) {
    x -= (x>>1)&0x55555555u;
    x = (x & 0x33333333u)+((x>>2)&0x33333333u);
    return (((x+(x>>4)) & 0x0f0f0f0fu)*0x01010101u)>>24;
}
#if defined(PICO_ON_DEVICE) && !defined(DW_TRIAL)
#define DW_HOT __attribute__((section(".time_critical.darwin")))
#else
#define DW_HOT
#endif
bool genome_valid(const Genome *g);
DW_HOT Plan compile_plan(const Genome *g);
uint32_t gate(uint8_t op, uint32_t a, uint32_t b, uint32_t c);
DW_HOT void generate_genome(Genome *g, uint32_t *r, unsigned family);
DW_HOT void vary(Individual *child, const Individual *donor, uint32_t *r, bool burst);
void make_problems(Problems *p, uint32_t seed, uint64_t epoch);
unsigned challenge_depth(uint64_t epoch);
uint32_t catalog_digest(uint32_t seed);
void make_deck(Deck *deck, const Problems *p, uint32_t seed, bool ood);
DW_HOT uint32_t execute(const Genome *g, const Plan *plan, uint32_t *v, const Frame *f, bool memory);
DW_HOT Score evaluate(const Genome *g, const Plan *plan, const Deck *decks, unsigned n, bool memory);
void prepare(Workspace *w, uint32_t seed, uint64_t generation);
void island_init(Island *s, Workspace *w, uint32_t seed, unsigned arm, bool random_only);
DW_HOT void island_steps(Island *s, Workspace *w, unsigned count);
void survey(const Island *s, Workspace *w, Survey *m);
void audit_leaders(Survey *m,uint32_t seed);
void upgrade_audits(Laboratory *lab);
bool confirm_leader(const Record *r, unsigned arm, uint32_t seed, Proof *proof);
void lab_init(Laboratory *lab, Workspace *work, uint32_t seed);
bool milestone(uint64_t gen);
void store_record(Laboratory *lab, Workspace *work);
bool lab_valid(const Laboratory *lab);
uint32_t checksum(const void *p, size_t n);
Header make_header(const Laboratory *lab);
bool header_valid(const Header *h);
bool snapshot_valid(const Header *h, const Laboratory *lab);
uint32_t arm_digest(const Island *s);

typedef void (*Writer)(const char *,size_t);
void write_status(const Laboratory *lab, const Hardware *hw, Writer write);
void write_record(const Record *record, Writer write);
void write_cell(const Cell *cell, Writer write);
void write_proof(const Proof *p,unsigned arm,Writer write);
void write_audit(const Survey *m,Writer write);
#endif
