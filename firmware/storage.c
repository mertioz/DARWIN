#include "storage.h"
#include "hardware/flash.h"
#include "hardware/watchdog.h"
#include "pico/flash.h"
#include "pico/stdlib.h"
#include <string.h>

_Static_assert(SLOT_START+SLOT_COUNT*DW_SLOT_BYTES<=PICO_FLASH_SIZE_BYTES,"Flash size");
_Static_assert(DW_SLOT_BYTES%FLASH_SECTOR_SIZE==0,"Alignment");
_Static_assert(sizeof(Header)==FLASH_PAGE_SIZE,"Header must be programmed last");
static const uint8_t *slot(unsigned k) {
    return (const uint8_t*)(XIP_BASE+SLOT_START+k*DW_SLOT_BYTES);
}
const uint8_t *saved_image(const Hardware *hw) {
    return hw->flash_sequence && hw->flash_slot<SLOT_COUNT ? slot(hw->flash_slot) : NULL;
}
static bool good(unsigned k) {
    return snapshot_valid((const Header*)slot(k),(const Laboratory*)(slot(k)+sizeof(Header)));
}

bool recover(Laboratory *lab,Hardware *hw) {
    hw->flash_slot=SLOT_COUNT;
    for (unsigned k=0;k<SLOT_COUNT;k++) {
        watchdog_update();
        const Header *h=(const Header*)slot(k);
        if (!header_valid(h)) continue;
        if (!good(k)) { hw->flash_failures++; continue; }
        hw->valid_slots++;
        if (h->sequence>hw->flash_sequence) {
            hw->flash_slot=k;
            hw->flash_sequence=h->sequence;
            hw->flash_crc=h->crc;
        }
    }
    if (!hw->flash_sequence) return false;
    memcpy(lab,saved_image(hw)+sizeof(Header),sizeof(*lab));
    return true;
}

/* Source buffers are exclusively in SRAM. Each lockout covers at most one
   sector, keeping the other core and USB interrupts out of XIP during writes. */
typedef struct { uint32_t at,n; const uint8_t *data; } Op;
static void __not_in_flash_func(write_flash)(void *raw) {
    Op *op=raw;
    if (op->data) flash_range_program(op->at,op->data,op->n);
    else flash_range_erase(op->at,op->n);
}
static bool apply(uint32_t at,uint32_t n,const void *data) {
    Op op={at,n,data};
    watchdog_update();
    return flash_safe_execute(write_flash,&op,1000)==PICO_OK;
}
static bool program(unsigned k,const Header *h,const Laboratory *lab) {
    uint32_t base=SLOT_START+k*DW_SLOT_BYTES;
    for (unsigned i=0;i<IMAGE_BYTES;i+=FLASH_SECTOR_SIZE)
        if (!apply(base+i,FLASH_SECTOR_SIZE,NULL)) return false;
    const uint8_t *src=(const uint8_t*)lab;
    uint32_t at=base+sizeof(Header);
    unsigned n=sizeof(*lab);
    while (n>=FLASH_PAGE_SIZE) {
        unsigned bytes=n>=FLASH_SECTOR_SIZE ? FLASH_SECTOR_SIZE : (n/FLASH_PAGE_SIZE)*FLASH_PAGE_SIZE;
        if (!apply(at,bytes,src)) return false;
        src+=bytes; at+=bytes; n-=bytes;
    }
    if (n) {
        static _Alignas(4) uint8_t page[FLASH_PAGE_SIZE];
        memset(page,0xff,sizeof(page)); memcpy(page,src,n);
        if (!apply(at,FLASH_PAGE_SIZE,page)) return false;
    }
    if (checksum(slot(k)+sizeof(Header),sizeof(*lab))!=h->crc) return false;
    if (!apply(base,sizeof(*h),h)) return false;
    return good(k);
}

bool commit_state(Laboratory *lab,Hardware *hw) {
    if (hw->program_bytes>SLOT_START || !lab_valid(lab)) return false;
    lab->checkpoint=hw->flash_sequence+1;
    Header h=make_header(lab);
    unsigned start=hw->flash_slot<SLOT_COUNT ? (hw->flash_slot+1)%SLOT_COUNT : 0;
    for (unsigned attempt=0;attempt<2;attempt++) {
        unsigned k=(start+attempt)%SLOT_COUNT;
        bool valid=good(k);
        if (program(k,&h,lab)) {
            if (!valid && hw->valid_slots<SLOT_COUNT) hw->valid_slots++;
            hw->flash_slot=k;
            hw->flash_sequence=h.sequence;
            hw->flash_crc=h.crc;
            return true;
        }
        if (valid && !good(k) && hw->valid_slots) hw->valid_slots--;
        hw->flash_failures++;
    }
    lab->checkpoint=hw->flash_sequence;
    return false;
}
