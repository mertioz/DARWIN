/* Same storage.c as the board, substituting only the hardware primitives.
   NOR flash can only change a one to a zero without a sector erase. */
#include "storage.h"
#include "hardware/flash.h"
#include <assert.h>
#include <setjmp.h>
#include <stdio.h>
#include <string.h>

_Alignas(8) uint8_t test_flash[PICO_FLASH_SIZE_BYTES];
static _Alignas(8) uint8_t base[PICO_FLASH_SIZE_BYTES];
static Laboratory live,restored;
static Hardware hw;
static Workspace work[2];
static unsigned op_count,cut_after,fail_at;
static jmp_buf power;

static void point(void) {
    op_count++;
    if (op_count==cut_after) longjmp(power,1);
}
void flash_range_erase(uint32_t offset,size_t n) {
    assert(offset>=SLOT_START && offset%FLASH_SECTOR_SIZE==0);
    assert(offset+n<=SLOT_START+SLOT_COUNT*DW_SLOT_BYTES);
    assert(offset+n<=sizeof(test_flash) && n==FLASH_SECTOR_SIZE);
    memset(test_flash+offset,0xff,n/2); point();
    memset(test_flash+offset+n/2,0xff,n/2); point();
}
void flash_range_program(uint32_t offset,const uint8_t *input,size_t n) {
    assert(offset>=SLOT_START && offset%FLASH_PAGE_SIZE==0);
    assert(offset+n<=SLOT_START+SLOT_COUNT*DW_SLOT_BYTES);
    assert(offset+n<=sizeof(test_flash) && n%FLASH_PAGE_SIZE==0);
    for (unsigned i=0;i<n;i++) {
        assert((test_flash[offset+i]&input[i])==input[i]);
        test_flash[offset+i]&=input[i];
        if ((i+1)%128==0) point();
    }
}
int flash_safe_execute(void (*fn)(void*),void *op,unsigned timeout) {
    assert(timeout==1000);
    if (fail_at && op_count>=fail_at) return -1;
    fn(op); return 0;
}
static void reboot(unsigned expected) {
    Hardware boot={0};
    assert(recover(&restored,&boot));
    assert(boot.flash_sequence==expected && restored.checkpoint==expected);
    assert(lab_valid(&restored));
}
static void attempt(unsigned p,const Hardware *prev) {
    memcpy(test_flash,base,sizeof(base));
    hw=*prev;
    cut_after=p; op_count=0; fail_at=0;
    if (!setjmp(power)) {
        bool ok=commit_state(&live,&hw);
        assert(ok && !p);
    }
}
int main(void) {
    memset(test_flash,0xff,sizeof(test_flash));
    memset(test_flash,0x55,SLOT_START);
    assert(!recover(&live,&hw));
    lab_init(&live,work,DW_SEED);
    store_record(&live,work);
    for (unsigned i=1;i<=SLOT_COUNT;i++) {
        for (unsigned k=0;k<2;k++) island_steps(live.island+k,work+k,3);
        assert(commit_state(&live,&hw));
        assert(hw.flash_slot==i-1 && hw.valid_slots==i);
    }
    memcpy(base,test_flash,sizeof(base));
    Hardware prev=hw;
    live.paused=1;
    attempt(0,&prev);
    unsigned total=op_count;
    assert(hw.flash_slot==0);
    reboot(SLOT_COUNT+1);
    /* A partial header may already contain the complete CRC. Either intact
       version is legal. No mixture of two payloads is ever accepted. */
    for (unsigned i=1;i<=total;i++) {
        attempt(i,&prev);
        Hardware boot={0};
        assert(recover(&restored,&boot));
        assert(boot.flash_sequence==SLOT_COUNT || boot.flash_sequence==SLOT_COUNT+1);
        assert((restored.paused!=0)==(boot.flash_sequence==SLOT_COUNT+1));
        assert(!memcmp(test_flash,base,SLOT_START));
    }
    cut_after=0;
    attempt(0,&prev);
    test_flash[SLOT_START+FLASH_PAGE_SIZE+1111]^=1;
    reboot(SLOT_COUNT);
    test_flash[SLOT_START+(SLOT_COUNT-1)*DW_SLOT_BYTES+32]^=1;
    reboot(SLOT_COUNT-1);
    memcpy(test_flash,base,sizeof(base));
    fail_at=3; op_count=0; hw=prev;
    assert(!commit_state(&live,&hw));
    assert(hw.flash_sequence==SLOT_COUNT && live.checkpoint==SLOT_COUNT);
    reboot(SLOT_COUNT);
    printf("PASS %u power cut positions, rotation, torn header, torn payload and failed interface\n",total);
    return 0;
}
