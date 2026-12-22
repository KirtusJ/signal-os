; Write-only instrumentation. Observer state is outside the 43-byte machine.
observe:
    cmp byte [W],'b'
    jne .r
    mov byte [FLASH],36
    jmp .timer
.r: cmp byte [W],'r'
    jne .timer
    mov byte [FLASH],128+36
.timer:
    cmp byte [W],'@'
    jne .sample
    test byte [FLASH],127
    jz .sample
    dec byte [FLASH]
.sample:
    ; Scope samples each arbitration instant including all-restText beats.
    cmp byte [W],'n'
    je .record
    cmp byte [S+2],1
    jne .done
    cmp byte [W],' '
    je .record
    cmp byte [W],'@'
    jne .done
    cmp byte [S+4],0
    jne .done
.record:
    mov esi,HISTORY+1
    mov edi,HISTORY
    mov ecx,31
    rep movsb
    mov al,[S+6]
    shl al,4
    or al,[S+7]
    mov [HISTORY+31],al
.done:
    ret

; Position in the back buffer, AL = ink. Helpers preserve row/column iterators.
%macro locate 2
    mov edi,FRAME+320*(%2)+(%1)
%endmacro
%macro box 5
    locate %1,%2
    mov ebx,%3
    mov ecx,%4
    mov al,%5
    call rect
%endmacro
%macro label 4
    locate %1,%2
    mov dl,%3
    mov esi,%4
    call text
%endmacro
rect:
    push rdi
    push rcx
.y: push rcx
    mov ecx,ebx
    rep stosb
    pop rcx
    sub edi,ebx
    add edi,320
    loop .y
    pop rcx
    pop rdi
    ret
text:
    lodsb
    test al,al
    jz .end
    call letter
    jmp text
.end: ret
letter:
    push rdi
    push rsi
    push rbx
    push rcx
    movzx eax,al
    lea esi,[font+rax*8]
    mov ebx,7
.row:
    lodsb
    mov ecx,5
.pixel:
    test al,16
    jz .off
    mov [rdi],dl
.off:
    shl al,1
    inc edi
    loop .pixel
    add edi,315
    dec ebx
    jnz .row
    pop rcx
    pop rbx
    pop rsi
    pop rdi
    add edi,6
    ret
draw:
    mov esi,backdrop
    mov edi,FRAME
    mov ecx,8000
    rep movsq
    cmp byte [S+2],0
    je .stopped
    label 10,73,7,pauseText
    cmp byte [S+6],0
    je .tempo
    ; Light follows the latched grant even with the speaker muted.
    movzx r8d,byte [S+6]
    box 257,11,10,4,28
    box 259,10,6,6,50
    box 258,17,9,1,[ink+r8-1]
    mov r9d,0
.beam:
    mov eax,r9d
    shr eax,3
    mov ecx,320
    imul eax,ecx
    mov edi,FRAME+320*12+256
    sub edi,r9d
    sub edi,eax
    mov byte [rdi],27
    lea edi,[rdi+rax*2+320]
    mov byte [rdi],27
    add r9d,2
    cmp r9d,38
    jb .beam
    jmp .tempo
.stopped:
    label 10,73,7,play
.tempo:
    label 92,73,5,tempo
    movzx eax,byte [S+3]
    lea esi,[rates+rax*4]
    call text
    mov esi,hz
    call text
    cmp byte [S+8],0
    jne .quiet
    label 184,73,7,sound
    jmp .owner
.quiet:
    label 184,73,6,mute
.owner:
    label 257,73,4,busText
    movzx eax,byte [S+6]
    test eax,eax
    jz .none
    mov dl,[ink+rax-1]
    mov esi,[names+rax*4-4]
    call text
    jmp .status
.none:
    mov esi,restText
    call text
.status:
    test byte [FLASH],127
    jz .view
    box 10,43,64,13,0
    test byte [FLASH],128
    jnz .back
    label 16,46,7,saved
    jmp .view
.back:
    label 16,46,8,restored
.view:
    cmp byte [S+9],0
    jne scope
    xor r12d,r12d
    mov r13d,S+10
    mov r14d,FRAME+320*89
.track:
    movzx r10d,byte [ink+r12]
    cmp byte [r13],0
    jne .awake
    mov r10d,4
.awake:
    lea edi,[r14+320*4+10]
    mov edx,r10d
    mov esi,[names+r12*4]
    call text
    lea edi,[r14+320*4+46]
    mov al,[r13+1]
    add al,'1'
    cmp byte [r13],0
    jne .len
    mov al,'-'
.len:
    call letter
    cmp [S],r12b
    jne .start
    lea edi,[r14+320+2]
    mov ebx,3
    mov ecx,13
    mov eax,r10d
    call rect
.start:
    xor r15d,r15d
    lea r11d,[r14+59]
.cell:
    movzx r9d,byte [r13+r15+3]
    mov r8d,9
    cmp [r13+1],r15b
    jb .disabled
    test r9d,r9d
    jz .fill
    mov r8d,r10d
    jmp .fill
.disabled:
    mov r8d,13
.fill:
    cmp [S],r12b
    jne .inside
    cmp [S+1],r15b
    jne .inside
    lea edi,[r11-321]
    mov ebx,30
    mov ecx,17
    mov al,5
    call rect
.inside:
    mov edi,r11d
    mov ebx,28
    mov ecx,15
    mov eax,r8d
    call rect
    lea edi,[r11+320*4+9]
    mov dl,4
    cmp r8d,9
    je .dot
    cmp r8d,13
    je .hidden
    mov dl,0
    jmp .note
.hidden:
    mov dl,3
.note:
    lea esi,[notes+r9*4]
    call text
    jmp .phase
.dot:
    mov al,'-'
    add edi,3
    call letter
.phase:
    cmp [r13+2],r15b
    jne .next
    lea edi,[r11+320*17+3]
    mov ebx,22
    mov ecx,2
    mov eax,r10d
    call rect
.next:
    add r11d,32
    inc r15d
    cmp r15d,8
    jb .cell
    add r14d,320*22
    add r13d,11
    inc r12d
    cmp r12d,3
    jb .track
    jmp flip

scope:
    label 10,91,5,scopeTitle
    label 144,91,4,nextTitle
    movzx eax,byte [S+5]
    mov dl,[ink+rax]
    mov esi,[names+rax*4]
    call text
    label 234,91,4,ticksTitle
    mov al,[S+4]
    add al,'0'
    call letter
    mov al,'/'
    call letter
    mov al,[S+3]
    add al,'0'
    call letter
    xor r12d,r12d
.col:
    imul edi,r12d,9
    add edi,FRAME+320*135+16
    mov al,3
    mov ebx,6
    mov ecx,1
    call rect
    movzx r9d,byte [HISTORY+r12]
    test r9d,r9d
    jz .skip
    mov ecx,r9d
    and ecx,7
    shl ecx,2
    imul edx,ecx,320
    sub edi,edx
    shr r9d,4
    mov al,[ink+r9-1]
    call rect
.skip:
    inc r12d
    cmp r12d,32
    jb .col
    label 10,142,7,legend1
    label 76,142,6,legend2
    label 142,142,8,legend3
    label 228,142,5,returnText
flip:
    mov esi,FRAME
    mov edi,0xa0000
    mov ecx,8000
    rep movsq
    ret
ink db 7,6,8
names dd cape,bellText,buoy
cape db 'CAPE',0
bellText db 'BELL',0
buoy db 'BUOY',0
play db 'SPACE PLAY',0
pauseText db 'SPACE PAUSE',0
tempo db 'T ',0
rates db '        ',' 83',0,'125',0,'167',0,'208',0,'250',0,'292',0
hz db ' MS',0
sound db 'Q SOUND',0
mute db 'Q MUTED',0
busText db 'OUT ',0
restText db 'REST',0
saved db 'SAVED',0
restored db 'RESTORED',0
scopeTitle db 'LAST 32 GRANTS',0
nextTitle db 'NEXT ',0
ticksTitle db 'TICKS ',0
legend1 db '01 CAPE',0
legend2 db '02 BELL',0
legend3 db '03 BUOY',0
returnText db 'V BACK',0
notes db '- ',0,0,'C4',0,0,'D4',0,0,'E4',0,0,'G4',0,0,'A4',0,0,'C5',0,0,'D5',0,0
