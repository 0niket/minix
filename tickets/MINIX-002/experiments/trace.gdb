set pagination off
set architecture i386
target remote 127.0.0.1:PORT
dump binary memory reset.bin 0x7c00 0x7e00
hbreak *0x7c00
continue
dump binary memory loaded.bin 0x7c00 0x7e00
delete breakpoints
set $i=0
while $i < 500
  printf "STEP %04x:%04x op=%02x ax=%04x ss=%04x sp=%04x dx=%04x IF=%d\n", $cs,$eip,*(unsigned char*)$eip,$eax&65535,$ss,(unsigned int)$esp&65535,$edx&65535,((unsigned int)$eflags>>9)&1
  if *(unsigned char*)$eip == 244
    loop_break
  end
  stepi
  set $i=$i+1
end
detach
