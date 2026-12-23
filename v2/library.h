/* Persisted, pointer-free. A skill is a whole executable circuit, not a score.
   The spectrum dictionary stores frequencies of independently inferred classes. */
#define DW_CLASSES 48
#define DW_RECENT 32
enum { NO_PRIOR=1, NO_LINK=2, NO_LATCH=4, NO_VAULT=8 };
typedef struct {
    uint64_t checks, writes, links, imports, guided, signatures, visits;
    uint64_t source[DW_TASKS];
    uint32_t prediction, naive, support, classes, mask;
    uint16_t anchor[6];
} Evidence;
typedef struct {
    uint64_t id;
    uint32_t key, hits;
} Pattern;
typedef struct {
    Cell skill[DW_TASKS];
    Pattern patterns[DW_CLASSES];
    uint32_t recent[DW_RECENT];
    uint64_t ids[DW_RECENT];
    uint64_t sources[DW_FAMILIES*DW_BANDS][DW_TASKS];
    uint64_t linked[DW_FAMILIES*DW_BANDS];
    uint32_t fallback[3], prior[3], simplicity[3], estimate[3];
    uint64_t base_id[3];
    uint64_t last[DW_TASKS];
    uint32_t flags;
    Evidence ev;
} Library;
bool duet(const Genome *first,unsigned left,const Genome *second,unsigned right,Genome *result);
