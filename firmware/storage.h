#pragma once
#include "darwin.h"
#define SLOT_COUNT 24u
#define SLOT_START (1024u*1024u)
#define IMAGE_BYTES (sizeof(Header)+sizeof(Laboratory))
bool recover(Laboratory *lab,Hardware *hw);
bool commit_state(Laboratory *lab,Hardware *hw);
const uint8_t *saved_image(const Hardware *hw);
