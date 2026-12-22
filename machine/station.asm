; BREAKWATER / 64-bit PC binding. No per-job code in the executive.
bits 64
org 0x10000
%include "out/panel.inc"
%define W        0x40000
%define S        W+16
%define AUDIO    W+102
%define PREFIX   W+4096
%define RAW      W+4097
%define CLOCK    W+4098
%define LAST     W+4099
%define FLASH    W+4100
%define HISTORY  W+4128
%define PREV     W+4160
%define STEPS    W+4168
%define FRAME    0x50000
%define IDT      0x60000
%define STACK    0x80000
%define UART     0x3f8
%macro writeport 2
    mov dx,%1
    mov al,%2
    out dx,al
%endmacro
entry:
    mov ax,16
    mov ds,ax
    mov es,ax
    mov ss,ax
    mov esp,STACK
    cld
    mov edi,W
    mov ecx,1024
    xor eax,eax
    rep stosq
    mov rax,0x0706050403020100
    mov [W+1],rax
    mov esi,INITIAL
    mov edi,S
    mov ecx,86
    rep movsb
    ; VGA palette, 6-bit components
    writeport 0x3c8,0
    inc dx
    mov esi,palette
    mov ecx,768
    rep outsb
    writeport UART+1,0
    writeport UART+3,0x80
    writeport UART,1
    writeport UART+1,0
    writeport UART+3,3
    writeport UART+2,7
    writeport UART+4,3
    ; All 256 gates point to a fail-stop stub except IRQ0.
    mov edi,IDT
    mov ecx,256
    mov eax,fault
.idt:
    call gate
    loop .idt
    mov edi,IDT+32*16
    mov eax,irq0
    call gate
    lidt [idtr]
    ; Rebase both PICs. Unmask only the periodic timer.
    writeport 0x20,0x11
    writeport 0xa0,0x11
    writeport 0x21,32
    writeport 0xa1,40
    writeport 0x21,4
    writeport 0xa1,2
    writeport 0x21,1
    writeport 0xa1,1
    writeport 0x21,0xfe
    writeport 0xa1,0xff
    writeport 0x43,0x34
    writeport 0x40,0x34       ; 49716 = 0xc234, approximately 24 Hz
    writeport 0x40,0xc2
    mov byte [LAST],255
    call speaker
    call draw
    mov al,0xfc               ; trace ready marker
    out 0xe9,al
idle:
    sti
    hlt
    cli
    cmp byte [CLOCK],0
    jne devices
    mov al,'@'
    call react
devices:
    mov r14d,32
.key:
    dec r14d
    js serial
    ; Read translated make codes. The Emperor admission function absorbs
    ; prefixes, continuation and releases before a command is dispatched.
    in al,0x64
    test al,1
    jz serial
    in al,0x60
    mov [RAW],al
    mov edi,RAW
    mov esi,1
    movzx edx,byte [PREFIX]
    mov ecx,KEYS
    call P64F
    mov rdx,rax
    shr rdx,32
    mov [PREFIX],dl
    test eax,eax
    jz .key
    movzx eax,byte [RAW]
    mov al,[scan+rax]
    call react
    jmp .key
serial:
    mov r15d,128
.poll:
    ; DC3 selects external tick input. DC1 restores the hardware clock.
    ; Bound each batch so that painting resumes even under continuous input.
    mov dx,UART+5
    in al,dx
    cmp al,255
    je .paint
    test al,1
    jz .paint
    mov dx,UART
    in al,dx
    cmp al,19
    je .external
    cmp al,17
    je .internal
    cmp al,'@'
    jne .dispatch
    cmp byte [CLOCK],0
    je .used
.dispatch:
    call react
.used:
    dec r15d
    jnz .poll
    jmp .paint
.external:
    mov byte [CLOCK],1
    mov al,0xfd
    out 0xe9,al
    jmp .paint
.internal:
    mov byte [CLOCK],0
    mov al,0xfe
    out 0xe9,al
.paint:
    call draw
    jmp idle
gate:
    mov [rdi],ax
    mov word [rdi+2],8
    mov word [rdi+4],0x8e00
    mov edx,eax
    shr edx,16
    mov [rdi+6],dx
    mov qword [rdi+8],0
    add edi,16
    ret
idtr: dw 4095
      dq IDT
irq0:
    push rax
    mov al,0x20
    out 0x20,al
    pop rax
    iretq
fault:
    cli
    mov al,0xff
    out 0xe9,al
    in al,0x61
    and al,0xfc
    out 0x61,al
    mov edi,0xa0000
    mov ecx,8000
    mov rax,0x0606060606060606
    rep stosq
    hlt
    jmp fault

; One logical instant. Each entry calls an admitted System V function.
; Input slice length = 1, so the event count also fits in a single wire.
; All source and result indices are static and disjoint for a given call.
react:
    push rbx
    mov [W],al
    mov ebx,CALLS
.one:
    movzx edi,word [rbx+10]
    add edi,W
    mov esi,1
    movzx edx,word [rbx+8]
    movzx edx,byte [W+rdx]
    mov ecx,[rbx+4]
    mov eax,[rbx]
    call rax
    movzx edi,word [rbx+12]
    mov [W+1+rdi],al
    shr rax,32
    mov [W+rdi],al
    add ebx,16
    cmp ebx,CALLS+16*NCALLS
    jb .one
    mov esi,PINS
    mov edi,S
    mov ecx,87
.commit:
    movzx eax,word [rsi]
    mov al,[W+rax]
    stosb
    add esi,2
    loop .commit
    call speaker
    ; Trace frame marker, input, 43 live + 43 saved + speaker enable/pitch.
    mov al,0xfb
    out 0xe9,al
    mov al,[W]
    out 0xe9,al
    mov esi,S
    mov ecx,87
    mov dx,0xe9
    rep outsb
    call observe
    pop rbx
    ret

speaker:
    movzx ecx,byte [AUDIO]
    cmp cl,[LAST]
    je .done
    mov [LAST],cl
    in al,0x61
    and al,0xfc
    out 0x61,al
    test ecx,ecx
    jz .done
    mov al,0xb6
    out 0x43,al
    mov ax,[divisors+rcx*2]
    out 0x42,al
    mov al,ah
    out 0x42,al
    in al,0x61
    or al,3
    out 0x61,al
.done:
    ret
divisors: dw 0,4561,4063,3620,3044,2712,2280,2031
scan:
    db 0,0,'123'
    times 15-($-scan) db 0
    db 9,'qw',0,'rt'
    times 30-($-scan) db 0
    db 'asd'
    times 38-($-scan) db 0
    db 108
    times 45-($-scan) db 0
    db 'x',0,'vbnm'
    times 57-($-scan) db 0
    db ' '
    times 256-($-scan) db 0

%include "machine/display.inc"
times 0x4000-($-$$) db 0
incbin "out/program.bin"
align 16
palette: incbin "out/pal.bin"
font: incbin "out/font.bin"
backdrop: incbin "out/sky.bin"
