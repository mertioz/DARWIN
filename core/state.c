#include "darwin.h"
#include <stddef.h>

uint32_t checksum(const void *p,size_t n) {
    const uint8_t *bytes=p;
    uint32_t v=DW_FULL;
    for (size_t i=0;i<n;i++) {
        v^=bytes[i];
        for (unsigned j=0;j<8;j++) v=(v>>1)^((0u-(v&1u))&0xedb88320u);
    }
    return ~v;
}

Header make_header(const Laboratory *lab) {
    Header h={0};
    h.magic=DW_MAGIC; h.version=DW_VERSION; h.size=sizeof(*lab);
    h.crc=checksum(lab,sizeof(*lab));
    h.sequence=lab->checkpoint;
    h.generation=lab->island[0].gen;
    h.header_crc=checksum(&h,offsetof(Header,header_crc));
    return h;
}

bool header_valid(const Header *h) {
    return h->magic==DW_MAGIC && h->version==DW_VERSION && h->size==sizeof(Laboratory) &&
           h->sequence!=0 && h->header_crc==checksum(h,offsetof(Header,header_crc));
}

bool snapshot_valid(const Header *h,const Laboratory *lab) {
    return header_valid(h) && h->crc==checksum(lab,sizeof(*lab)) &&
           h->sequence==lab->checkpoint && h->generation==lab->island[0].gen && lab_valid(lab);
}

/* Avoid C struct padding and island-specific IDs in reproducibility tests. */
uint32_t arm_digest(const Island *s) {
    uint32_t digest=mix32(s->rng);
    for (unsigned i=0;i<DW_CELLS;i++) {
        const Cell *c=s->cell+i;
        digest=mix32(digest^(c->who.id ? checksum(&c->who.g,sizeof(Genome)) : 0));
        digest=mix32(digest^checksum(&c->train,sizeof(Score)));
    }
    return digest;
}
