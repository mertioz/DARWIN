cmake_minimum_required(VERSION 3.20)
set(PICO_BOARD pico2_w CACHE STRING "Physical board")
include($ENV{PICO_SDK_PATH}/external/pico_sdk_import.cmake)
project(darwin C CXX ASM)
set(CMAKE_C_STANDARD 11)
set(CMAKE_CXX_STANDARD 17)
pico_sdk_init()
add_executable(darwin
  firmware/main.c firmware/storage.c firmware/chime.c
  core/evolution.c core/state.c core/report.c core/tasks.c core/vm.c)
target_include_directories(darwin PRIVATE core firmware)
target_compile_definitions(darwin PRIVATE
  PICO_STACK_SIZE=4096 PICO_CORE1_STACK_SIZE=4096 PICO_USE_STACK_GUARDS=1
  PICO_ENABLE_USB_RESET_VIA_BAUD_RATE=0 PICO_ENABLE_USB_RESET_VIA_VENDOR_INTERFACE=0
  PICO_STDIO_USB_CONNECT_WAIT_TIMEOUT_MS=0 PICO_STDIO_USB_STDOUT_TIMEOUT_US=400000
  PICO_STDIO_USB_DEFAULT_CRLF=0 PICO_STDIO_DEFAULT_CRLF=0
  PICO_PRINTF_SUPPORT_LONG_LONG=1 CFG_TUD_CDC_TX_BUFSIZE=512
  USBD_PRODUCT="DARWIN Pico 2 W")
target_compile_options(darwin PRIVATE -O3 -fstack-usage -ffunction-sections -fdata-sections)
set_source_files_properties(firmware/main.c firmware/storage.c firmware/chime.c core/evolution.c core/state.c
  core/report.c core/tasks.c core/vm.c PROPERTIES COMPILE_OPTIONS "-Wall;-Wextra;-Werror")
target_link_libraries(darwin PRIVATE pico_stdlib pico_multicore pico_flash hardware_flash hardware_watchdog hardware_clocks pico_cyw43_arch_none hardware_pio)
pico_generate_pio_header(darwin ${CMAKE_CURRENT_LIST_DIR}/firmware/chime.pio)
pico_set_program_name(darwin "DARWIN")
option(DW_V2 "Cumulative island and matched V1 reference" OFF)
if(DW_V2)
  target_compile_definitions(darwin PRIVATE DW_V2=1)
  pico_set_program_version(darwin "2.0.0")
else()
  pico_set_program_version(darwin "1.4.0")
endif()
pico_enable_stdio_usb(darwin 1)
pico_enable_stdio_uart(darwin 0)
option(DW_TRIAL "Run an ephemeral SRAM-only hardware check" OFF)
if(DW_TRIAL)
  pico_set_binary_type(darwin no_flash)
  target_compile_definitions(darwin PRIVATE DW_TRIAL=1)
endif()
pico_add_extra_outputs(darwin)
