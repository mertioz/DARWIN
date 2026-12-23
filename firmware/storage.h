#pragma once
#include "darwin.h"
#ifdef DW_V2
#define SLOT_COUNT 4u
#define SLOT_START (512u*1024u)
_Static_assert(SLOT_START+SLOT_COUNT*DW_SLOT_BYTES<=1024u*1024u,"V1 is reserved");
#else
#define SLOT_COUNT 24u
#define SLOT_START (1024u*1024u)
#endif
#define IMAGE_BYTES (sizeof(Header)+sizeof(Laboratory))
bool recover(Laboratory *lab,Hardware *hw);
bool commit_state(Laboratory *lab,Hardware *hw);
const uint8_t *saved_image(const Hardware *hw);
