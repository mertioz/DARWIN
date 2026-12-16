#pragma once
#include <stdint.h>
#include <stddef.h>
#define PICO_FLASH_SIZE_BYTES (4u*1024u*1024u)
#define FLASH_PAGE_SIZE 256u
#define FLASH_SECTOR_SIZE 4096u
extern _Alignas(8) uint8_t test_flash[PICO_FLASH_SIZE_BYTES];
#define XIP_BASE ((uintptr_t)test_flash)
void flash_range_erase(uint32_t offset,size_t n);
void flash_range_program(uint32_t offset,const uint8_t *input,size_t n);
