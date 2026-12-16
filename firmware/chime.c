#include "chime.h"
#include "chime.pio.h"
#include "hardware/clocks.h"
#include "hardware/gpio.h"
#include "hardware/pio.h"
#include "pico/stdlib.h"

#define PIN 18u
#define RATE 2700u
#define TICKS 32u
static PIO machine;
static uint sm, offset;
static bool playing;
static uint64_t tone_begin;
static bool ready, tested;
static uint64_t start;
Sound chime;

static bool setup(void) {
    if (!pio_claim_free_sm_and_add_program_for_gpio_range(&chime_program,&machine,&sm,&offset,PIN,1,false))
        return false;
    /* Only drive the external active-high transistor control. Neither the
       transducer nor its supply is connected to this GPIO by the firmware. */
    gpio_init(PIN);
    gpio_put(PIN,false);
    gpio_set_dir(PIN,GPIO_OUT);
    gpio_set_slew_rate(PIN,GPIO_SLEW_RATE_SLOW);
    gpio_set_drive_strength(PIN,GPIO_DRIVE_STRENGTH_2MA);
    gpio_pull_down(PIN);
    pio_sm_config cfg=chime_program_get_default_config(offset);
    sm_config_set_set_pins(&cfg,PIN,1);
    sm_config_set_jmp_pin(&cfg,PIN);
    sm_config_set_out_shift(&cfg,true,false,32);
    uint32_t div=(uint32_t)(((uint64_t)clock_get_hz(clk_sys)*256+RATE*TICKS/2)/(RATE*TICKS));
    sm_config_set_clkdiv_int_frac8(&cfg,div>>8,(uint8_t)div);
    if (pio_sm_init(machine,sm,offset,&cfg)!=PICO_OK) return false;
    pio_sm_set_pins_with_mask(machine,sm,0,1u<<PIN);
    if (pio_sm_set_consecutive_pindirs(machine,sm,PIN,1,true)!=PICO_OK) return false;
    pio_gpio_init(machine,PIN);
    gpio_set_input_enabled(PIN,true);
    pio_sm_set_enabled(machine,sm,true);
    chime.div256=div;
    return true;
}

static void begin_tone(void) {
    tone_begin=time_us_64();
    playing=true;
    pio_sm_put(machine,sm,(chime.cycles-1u)|(chime.duty==50 ? 256u : 0u));
}

bool chime_start(unsigned ms,uint64_t serial,bool commissioning) {
    uint64_t now=time_us_64();
    if (chime.busy || chime.errors || (start && now-start<12000000u)) return false;
    if (commissioning) {
        if (tested || serial!=0 || (ms!=20 && ms!=80)) return false;
        tested=true;
    } else if (!serial || serial<=chime.serial || (ms!=40 && ms!=60 && ms!=80)) return false;
    if (!ready) ready=setup();
    if (!ready || gpio_get(PIN) || !pio_sm_is_tx_fifo_empty(machine,sm)) {
        chime.errors++; return false;
    }
    start=time_us_64();
    chime.ms=ms;
    chime.serial=serial;
    chime.busy=1; chime.elapsed_us=0;
    chime.cycles=ms*RATE/1000u;
    chime.tones=0; chime.requested=ms==20 ? 1u : 11u;
    chime.duty=ms==80 ? 50u : 25u;
    chime.interval_us=(10000000u-ms*1000u)/10u;
    begin_tone();
    return true;
}

void chime_stop(void) {
    if (!chime.busy) return;
    /* Force the pad low before resetting the state machine. */
    gpio_set_outover(PIN,GPIO_OVERRIDE_LOW);
    pio_sm_set_enabled(machine,sm,false);
    pio_sm_clear_fifos(machine,sm);
    pio_sm_restart(machine,sm);
    pio_sm_exec(machine,sm,pio_encode_set(pio_pins,0));
    pio_sm_exec(machine,sm,pio_encode_jmp(offset));
    pio_sm_set_enabled(machine,sm,true);
    gpio_set_outover(PIN,GPIO_OVERRIDE_NORMAL);
    playing=false;
    chime.busy=0;
    chime.stops++;
    chime.elapsed_us=(uint32_t)(time_us_64()-start);
}

void chime_poll(void) {
    if (!chime.busy) return;
    uint64_t now=time_us_64();
    uint64_t elapsed=now-start;
    if (playing && !pio_sm_is_rx_fifo_empty(machine,sm)) {
        uint32_t result=pio_sm_get(machine,sm);
        playing=false;
        if (result!=UINT32_MAX || gpio_get(PIN)) {
            chime.errors++; chime_stop(); return;
        }
        chime.tones++;
        if (chime.tones==chime.requested) {
            chime.elapsed_us=(uint32_t)elapsed;
            chime.busy=0; chime.done++;
            return;
        }
    }
    if (elapsed>10500000u || (playing && now-tone_begin>200000u)) {
        chime.errors++; chime_stop(); return;
    }
    /* Absolute deadlines avoid adding USB and evaluation time to each period.
       Never bunch missed tones together. No sleeps, DMA or CPU busy waits. */
    if (!playing && elapsed>=(uint64_t)chime.tones*chime.interval_us && now-tone_begin>=700000u)
        begin_tone();
}
