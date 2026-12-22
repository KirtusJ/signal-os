; Legacy PC disk. BIOS reads six 32 KiB extents into low RAM.
bits 16
org 0x7c00
    jmp 0:start
start:
    cli
    xor ax,ax
    mov ds,ax
    mov es,ax
    mov ss,ax
    mov sp,0x7c00
    cld
    mov [disk],dl
    sti
.load:
    mov si,dap
    mov word [dap+2],64
    mov dl,[disk]
    mov ah,0x42
    int 0x13
    jc fail
    add word [dap+6],0x800
    add dword [dap+8],64
    cmp word [dap+6],0x4000
    jb .load
    mov ax,0x13
    int 0x10
    cli
    xor ax,ax
    mov ds,ax
    mov es,ax
    cld
    ; Keep everything under 1 MiB, including the stack.
    mov di,0x1000
    mov cx,0x2000
    rep stosw
    mov word [0x1000],0x2003
    mov word [0x2000],0x3003
    mov word [0x3000],0x4003
    mov di,0x4008             ; page zero stays unmapped
    mov eax,0x1003
.pages:
    cmp di,0x4080
    jne .rw
    and al,0xfd               ; payload 0x10000..0x3ffff supervisor read-only
.rw:
    cmp di,0x4200
    jne .emit
    or al,2
.emit:
    stosd
    add di,4
    add eax,4096
    cmp di,0x5000
    jb .pages
    lgdt [gdtr]
    mov eax,0x20
    mov cr4,eax
    mov eax,0x1000
    mov cr3,eax
    mov ecx,0xc0000080
    rdmsr
    or eax,1<<8
    wrmsr
    mov eax,cr0
    or eax,0x80010001         ; PG, WP, PE
    mov cr0,eax
    jmp dword 8:0x10000
fail:
    mov ax,0x0e45
    int 0x10
    cli
    hlt
    jmp fail
align 8
gdt: dq 0,0x00af9a000000ffff,0x00cf92000000ffff
gdtr: dw 23
    dd gdt
disk: db 0
align 4
dap: db 16,0
    dw 64,0,0x1000
    dq 1
times 510-($-$$) db 0
dw 0xaa55
