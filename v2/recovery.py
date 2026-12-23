"""One supervised watchdog restart from an authenticated, verified V2 pause."""
from migrate import NEW,Client,wait_status,require,maintenance,release,usb,checkpoint,save,time
def test():
    with Client() as c:
        begin=wait_status(c,lambda x:x['online'] and not x['cooldown'] and not x['status']['audio']['busy'])
        require(begin['status']['version']==131072 and not begin['status']['paused'],'Not a running V2')
        save(NEW/'before.json',begin)
        require(c.call('pause',post=True).get('ok'),'Pause failed')
        paused=wait_status(c,lambda s:s['online'] and s['status']['paused'] and not s['archive_fault'])
        save(NEW/'paused.json',paused)
        raw=checkpoint(c,NEW,paused)
        s=paused['status']
        maintenance(c)
        try:
            require(usb('REBOOT SAVED')[0].get('ok'),'Reboot denied')
            time.sleep(6)
            back=usb('STATUS')[0]
            save(NEW/'boot.json',back)
            require(all(back[k]==s[k] for k in ('serial','gen','arms','bench_crc','crc','seq','paused','active_us','seed','led','faults')),'Boot mismatch')
            require(back['boots']==s['boots']+1,'No new boot')
        finally: release()
        wait_status(c,lambda x:x['online'] and x['status']['boots']==back['boots'] and not x['cooldown'])
        require(c.call('resume',post=True).get('ok'),'Resume failed')
        after=wait_status(c,lambda x:x['online'] and x['status']['gen']>s['gen'] and not x['archive_fault'])
        save(NEW/'after.json',after)
        cpy=after['status'].copy()
        cpy['gen']=s['gen']
        raw2=checkpoint(c,NEW,{'status':cpy})
        require(raw[256+56:]==raw2[256+56:],'Populations, libraries or measurements changed')
        print('Saved restart, bit-identical islands and records',s['gen'],after['status']['gen'],s['crc'])
if __name__=='__main__': test()
