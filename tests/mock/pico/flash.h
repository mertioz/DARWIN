#pragma once
#define PICO_OK 0
int flash_safe_execute(void (*fn)(void*),void *op,unsigned timeout);
