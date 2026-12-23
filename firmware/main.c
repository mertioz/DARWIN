#include "darwin.h"
#include "storage.h"
#include "chime.h"
#include "hardware/clocks.h"
#include "hardware/structs/watchdog.h"
#include "hardware/watchdog.h"
#include "pico/bootrom.h"
#include "pico/cyw43_arch.h"
#include "pico/flash.h"
#include "pico/multicore.h"
#include "pico/stdio_usb.h"
#include "pico/stdlib.h"
#include <stdio.h>
#include <string.h>

#define ASSESSMENT_DIGEST 0x538b155bu
#ifdef DW_V2
#define TREATMENT_DIGEST 0x6873ef12u
_Static_assert(sizeof(Laboratory)==100200,"Protocol and backup size");
#else
#define TREATMENT_DIGEST ASSESSMENT_DIGEST
#endif
#define CATALOG_DIGEST 0xfe3434a7u
#define SAVE_MS UINT64_C(1800000)
#define MIN_SAVE_MS UINT64_C(30000)
#define SENTRY 0x4c414233u
#define STACK_FILL 0xa581d9ceu
extern uint32_t __flash_binary_end, __bss_end__, __StackBottom, __StackOneBottom;
static Laboratory lab;
static Workspace work[DW_ARM];
static Hardware hw;
static Record live;
static Proof confirmed[DW_ARM];
static uint64_t boot_base, last_save, next_try, last_manual;
static uint32_t pending, second_busy, interval_busy[2], interval_start;
static char reply[16384];
static unsigned used;
static bool failed;
static bool startup_ok;
static uint64_t led_next;
static bool led_ready;

/* The onboard LED on a Pico 2 W is a CYW43 GPIO. No IP stack is linked,
   no association is attempted and the pin is never driven low. */
static void keep_led_on(void) {
    uint64_t now=time_us_64();
    if (now<led_next) return;
    hw.led_checks++;
    if (!led_ready) led_ready=cyw43_arch_init()==0;
    if (led_ready) {
        cyw43_arch_gpio_put(CYW43_WL_GPIO_LED_PIN,true);
        hw.led_on=cyw43_arch_gpio_get(CYW43_WL_GPIO_LED_PIN);
    }
    if (!hw.led_on) hw.led_errors++;
    led_next=now+(hw.led_on ? 30000000u : 3000000u);
}

static void paint(uint32_t *bottom) {
    uintptr_t sp;
    __asm volatile("mov %0, sp" : "=r"(sp));
    for (unsigned i=0;i<1024 && (uintptr_t)(bottom+i)+256u<sp;i++) bottom[i]=STACK_FILL;
}

static unsigned watermark(const uint32_t *bottom) {
    unsigned i=0;
    while (i<1024 && bottom[i]==STACK_FILL) i++;
    return 4096u-4u*i;
}

static void core1(void) {
    paint(&__StackOneBottom);
    if (!flash_safe_execute_core_init()) for (;;) __wfe();
    __atomic_store_n(&pending,0,__ATOMIC_RELEASE);
    __sev();
    for (;;) {
        unsigned n=__atomic_load_n(&pending,__ATOMIC_ACQUIRE);
        if (!n) { __wfe(); continue; }
        uint32_t begin=time_us_32();
        island_steps(lab.island+1,work+1,n);
        second_busy=time_us_32()-begin;
        __atomic_store_n(&pending,0,__ATOMIC_RELEASE);
        __sev();
    }
}

static void wait_core1(void) {
    while (__atomic_load_n(&pending,__ATOMIC_ACQUIRE)) __wfe();
}

static void advance(unsigned n) {
    uint32_t start=time_us_32();
    __atomic_store_n(&pending,n,__ATOMIC_RELEASE);
    __sev();
    island_steps(lab.island,work,n);
    uint32_t first_busy=time_us_32()-start;
    interval_busy[0]+=first_busy;
    wait_core1();
    interval_busy[1]+=second_busy;
#ifdef DW_V2
    hw.engine_us[0]+=first_busy;
    hw.engine_us[1]+=second_busy;
#endif
    lab.active_us+=time_us_32()-start;
}

static uint64_t now_ms(void) { return time_us_64()/1000u; }
static void telemetry(void) {
    chime_poll();
    hw.audio=chime;
    hw.boot_ms=now_ms(); hw.uptime_ms=boot_base+hw.boot_ms;
    hw.active_us=lab.active_us; hw.save_age_ms=hw.boot_ms-last_save;
    hw.stack_used[0]=watermark(&__StackBottom);
    hw.stack_used[1]=watermark(&__StackOneBottom);
    uint32_t then=time_us_32();
    if (then-interval_start>=5000000u) {
        hw.wall_us=then-interval_start;
        hw.busy_us[0]=interval_busy[0]; hw.busy_us[1]=interval_busy[1];
        interval_busy[0]=interval_busy[1]=0;
        interval_start=then;
    }
}

static bool persist(void) {
#ifdef DW_TRIAL
    return false;
#else
    lab.uptime_ms=boot_base+now_ms();
    if (!commit_state(&lab,&hw)) {
        next_try=now_ms()+300000u;
        lab.failures++;
        return false;
    }
    last_save=now_ms();
    next_try=last_save+SAVE_MS;
    return true;
#endif
}

static void append(const char *s,size_t n) {
    if (n>sizeof(reply)-used) { failed=true; return; }
    memcpy(reply+used,s,n); used+=(unsigned)n;
}

static void respond(const char *s) {
    stdio_put_string(s,(int)strlen(s),true,false);
}

static bool decimal(const char *s,uint64_t *result) {
    uint64_t n=0;
    if (!*s) return false;
    for (;*s;s++) {
        if (*s<'0' || *s>'9' || n>(UINT64_MAX-(unsigned)(*s-'0'))/10u) return false;
        n=10*n+(unsigned)(*s-'0');
    }
    *result=n;
    return true;
}

static bool numbers(const char *s,uint64_t *args,unsigned n) {
    char tmp[21];
    for (unsigned k=0;k<n;k++) {
        unsigned i=0;
        while (*s && *s!=' ' && i<sizeof(tmp)-1) tmp[i++]=*s++;
        tmp[i]=0;
        if (!decimal(tmp,args+k)) return false;
        if (k+1<n) { if (*s!=' ') return false; s++; }
    }
    return *s==0;
}

static bool acknowledged(const uint64_t *args) {
    if (args[1]>=DW_ARM || args[3]>80 || !args[0] || args[0]>lab.serial ||
        lab.serial-args[0]>=DW_RECORDS) return false;
    Proof *p=confirmed+(unsigned)args[1];
    if (p->serial!=args[0] || p->crc!=args[2] || p->mean<7500) return false;
    for (unsigned i=0;i<6;i++) if (p->tasks[i]<5000) return false;
    for (unsigned i=0;i<4;i++) if (p->rounds[i]<7200) return false;
    if (!chime_start((unsigned)args[3],p->serial,false)) return false;
    p->serial=0;
    return true;
}

static int digit16(char c) {
    if (c>='0' && c<='9') return c-'0';
    if (c>='a' && c<='f') return c-'a'+10;
    return -1;
}

/* Offline replication of previously exported programs. This command is
   restricted to PAUSE and direct device maintenance. No search state,
   random stream or candidate archive is touched, even on invalid input. */
static bool recheck(const char *s) {
    if (!lab.paused || chime.busy) return false;
    char gen[21];
    unsigned n=0;
    while (s[n] && s[n]!=' ' && n<20) { gen[n]=s[n]; n++; }
    if (s[n]!=' ') return false;
    gen[n]=0;
    uint64_t value=0;
    if (!decimal(gen,&value) || value>lab.island[0].gen) return false;
    s+=n+1;
    if (strlen(s)!=2*DW_FOCI*sizeof(Genome)) return false;
    Survey *m=live.arm;
    memset(m,0,sizeof(*m));
    for (unsigned j=0;j<DW_FOCI;j++) {
        Genome *g=&m->champions[j].who.g;
        uint8_t *raw=(uint8_t*)g;
        for (unsigned i=0;i<sizeof(Genome);i++) {
            int a=digit16(*s++),b=digit16(*s++);
            if (a<0 || b<0) return false;
            raw[i]=(uint8_t)((a<<4)|b);
        }
        if (!genome_valid(g)) return false;
    }
    m->generation=value; m->epoch=value ? (value-1)/DW_EPOCH : 0;
    audit_leaders(m,lab.seed);
    write_audit(m,append);
    return true;
}

static void chunk(unsigned offset) {
    const uint8_t *data=saved_image(&hw);
    static const char digits[]="0123456789abcdef";
    if (!data || offset>=IMAGE_BYTES) { respond("{\"error\":\"missing\"}"); return; }
    unsigned n=IMAGE_BYTES-offset;
    if (n>1536) n=1536;
    int start=snprintf(reply,sizeof(reply),"{\"type\":\"chunk\",\"seq\":%llu,\"offset\":%u,\"data\":\"",
                       (unsigned long long)hw.flash_sequence,offset);
    used=(unsigned)start;
    for (unsigned i=0;i<n;i++) {
        uint8_t c=data[offset+i];
        reply[used++]=digits[c>>4]; reply[used++]=digits[c&15];
    }
    append("\"}\n",3);
}

static void request(const char *s) {
    used=0; failed=false;
    uint64_t value=0;
    uint64_t args[4];
    if (!strcmp(s,"STATUS")) {
        telemetry(); write_status(&lab,&hw,append);
    } else if (!strncmp(s,"RECHECK ",8)) {
        if (!recheck(s+8)) { respond("{\"error\":\"invalid_recheck\"}"); return; }
    } else if (!strncmp(s,"RECORD ",7) && decimal(s+7,&value) && value && value<=lab.serial &&
               lab.serial-value<DW_RECORDS) {
        write_record(lab.records+(value-1)%DW_RECORDS,append);
    } else if (!strcmp(s,"LIVE")) {
        for (unsigned i=0;i<DW_ARM;i++) survey(lab.island+i,work+i,live.arm+i);
        write_record(&live,append);
    } else if (!strncmp(s,"CHUNK ",6) && decimal(s+6,&value) && value<IMAGE_BYTES) {
        chunk((unsigned)value);
    } else if (!strncmp(s,"PROOF ",6) && numbers(s+6,args,2) && args[1]<DW_ARM &&
               args[0] && args[0]<=lab.serial && lab.serial-args[0]<DW_RECORDS) {
        const Record *record=lab.records+(args[0]-1)%DW_RECORDS;
        unsigned arm=(unsigned)args[1];
        uint32_t then=time_us_32();
        if (!confirm_leader(record,arm,lab.seed,confirmed+arm)) {
            respond("{\"error\":\"not_final\"}"); return;
        }
        confirmed[arm].us=time_us_32()-then;
        write_proof(confirmed+arm,arm,append);
    } else if (!strncmp(s,"ARCHIVED ",9) && numbers(s+9,args,4)) {
        respond(acknowledged(args) ? "{\"ok\":true}" : "{\"error\":\"not_eligible\"}");
        return;
    } else if (!strcmp(s,"COMMISSION GP18")) {
        /* Physical maintenance console only. Never routed by HTTP. */
        respond(chime_start(20,0,true) ? "{\"ok\":true}" : "{\"error\":\"blocked\"}");
        return;
    } else if (!strcmp(s,"COMMISSION GP18 SERIES")) {
        respond(chime_start(80,0,true) ? "{\"ok\":true}" : "{\"error\":\"blocked\"}");
        return;
    } else if (!strcmp(s,"MUTE")) {
        chime_stop();
        respond("{\"ok\":true}");
        return;
    } else if (!strcmp(s,"PAUSE") || !strcmp(s,"RESUME") || !strcmp(s,"SAVE")) {
        if (!startup_ok) { respond("{\"error\":\"selftest\"}"); return; }
        bool change=strcmp(s,"SAVE")!=0;
        unsigned old=lab.paused, target=change ? (unsigned)(*s=='P') : old;
        if (change && old==target) { respond("{\"ok\":true,\"changed\":false}"); return; }
        if (last_manual && now_ms()-last_manual<MIN_SAVE_MS) {
            respond("{\"error\":\"cooldown\"}"); return;
        }
        last_manual=now_ms();
        lab.paused=target;
        if (!persist()) {
            lab.paused=old; respond("{\"error\":\"flash\"}"); return;
        }
        respond("{\"ok\":true,\"changed\":true}");
        return;
    } else if (!strcmp(s,"REBOOT SAVED")) {
        if (!hw.flash_sequence) { respond("{\"error\":\"missing\"}"); return; }
        respond("{\"ok\":true}"); sleep_ms(100);
        watchdog_reboot(0,0,20);
        for (;;) __wfe();
    } else if (!strcmp(s,"BOOTSEL DARWIN")) {
        respond("{\"ok\":true}"); sleep_ms(100);
        rom_reset_usb_boot(0,1);
        for (;;) __wfe();
    } else {
        hw.uart_errors++; respond("{\"error\":\"invalid\"}"); return;
    }
    if (!failed && used) stdio_put_string(reply,(int)used,false,false);
    else respond("{\"error\":\"size\"}");
}

static void poll_usb(void) {
    static char line[2048];
    static unsigned n;
    static bool invalid;
    if (!stdio_usb_connected()) { n=0; invalid=false; return; }
    for (unsigned i=0;i<2048;i++) {
        int c=getchar_timeout_us(0);
        if (c<0) return;
        if (c=='\r') continue;
        if (c=='\n') {
            line[n]='\0';
            if (!invalid && n) request(line);
            else if (invalid) { hw.uart_errors++; respond("{\"error\":\"line\"}"); }
            n=0; invalid=false;
            return;
        }
        if (c<32 || c>126 || n+1>=sizeof(line)) invalid=true;
        else line[n++]=(char)c;
    }
}

static void benchmark(void) {
    lab_init(&lab,work,DW_SEED);
    uint32_t begin=time_us_32();
    for (unsigned n=0;n<128;n+=4) { advance(4); watchdog_update(); }
    hw.bench_us=time_us_32()-begin;
    hw.bench_evals=2u*128u*DW_BATCH;
    for (unsigned k=0;k<DW_ARM;k++) hw.bench_crc[k]=arm_digest(lab.island+k);
    uint32_t then=time_us_32();
    hw.catalog_crc=catalog_digest(DW_SEED);
    hw.catalog_us=time_us_32()-then;
}

int main(void) {
    paint(&__StackBottom);
    hw.watchdog=watchdog_enable_caused_reboot();
    hw.boot_reason=watchdog_hw->reason;
    if (hw.watchdog && watchdog_hw->scratch[0]==SENTRY) {
        if (++watchdog_hw->scratch[1]>=3) {
            watchdog_hw->scratch[0]=0;
            rom_reset_usb_boot(0,1);
        }
    } else watchdog_hw->scratch[1]=0;
    watchdog_hw->scratch[0]=SENTRY;
    watchdog_enable(8000,false);
    keep_led_on();
    stdio_init_all();
    hw.sys_hz=clock_get_hz(clk_sys);
#ifndef DW_TRIAL
    hw.program_bytes=(uint32_t)(uintptr_t)&__flash_binary_end-XIP_BASE;
#endif
    hw.ram_static=(uint32_t)(uintptr_t)&__bss_end__-SRAM_BASE;
    pending=1;
    multicore_launch_core1(core1);
    wait_core1();
    benchmark();
#ifdef DW_V2
    hw.engine_us[0]=hw.engine_us[1]=0;
#endif
#ifdef DW_TRIAL
    bool restored=false;
#else
    bool restored=recover(&lab,&hw);
#endif
    if (restored) upgrade_audits(&lab);
    if (!restored) {
        lab_init(&lab,work,DW_SEED);
        store_record(&lab,work);
    }
    boot_base=lab.uptime_ms; lab.boots++;
    if (hw.watchdog) lab.failures++;
    startup_ok=hw.bench_crc[0]==TREATMENT_DIGEST && hw.bench_crc[1]==ASSESSMENT_DIGEST &&
               hw.catalog_crc==CATALOG_DIGEST;
    if (!startup_ok) {
        lab.failures++; lab.paused=1;
    }
    last_save=now_ms(); next_try=last_save+SAVE_MS;
    interval_busy[0]=interval_busy[1]=0; interval_start=time_us_32();
    if (!restored && !lab.paused) persist();
    for (;;) {
        watchdog_update();
#ifdef DW_TRIAL
        if (now_ms()>180000u) { watchdog_reboot(0,0,20); for (;;) __wfe(); }
#endif
        if (watchdog_hw->scratch[0] && now_ms()>60000u) watchdog_hw->scratch[0]=0;
        poll_usb();
        keep_led_on();
        if (!lab.paused) {
            uint64_t gen=lab.island[0].gen;
            unsigned n=4u-(unsigned)(gen%4u);
            if (gen%DW_EPOCH==0) n=1;
            advance(n);
            if (milestone(lab.island[0].gen)) store_record(&lab,work);
            if (!chime.busy && now_ms()>=next_try) persist();
        } else sleep_ms(2);
        telemetry();
    }
}
