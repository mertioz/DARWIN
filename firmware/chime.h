#pragma once
#include "darwin.h"
bool chime_start(unsigned ms,uint64_t serial,bool commissioning);
void chime_poll(void);
void chime_stop(void);
extern Sound chime;
