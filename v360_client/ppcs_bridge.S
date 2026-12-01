// Private local RPC to the original ARM64 SDK. No listening socket.
// Request: op,u32 arg1,u32 arg2,u32 payload_size,body (all LE).
// Response: i32 result,u32 payload_size,body.
.macro address reg, symbol
    adrp \reg, \symbol
    add \reg, \reg, :lo12:\symbol
.endm
.text
.global _start
.type _start,%function
_start:
    mov x29, #0
    mov x30, #0
    mov x0, sp
    mov x1, #0
    address x2, main
    address x3, structors
    b __libc_init

.global main
.type main,%function
main:
    stp x29,x30,[sp,#-96]!
    stp x19,x20,[sp,#16]
    stp x21,x22,[sp,#32]
    stp x23,x24,[sp,#48]
    stp x25,x26,[sp,#64]
    stp x27,x28,[sp,#80]
    mov x29,sp
    mov w0,#1
    bl dup
    mov w20,w0
    mov w0,#2
    mov w1,#1
    bl dup2 // Native printf must not corrupt the binary RPC stream.
    address x0, library
    mov w1,#2
    bl dlopen
    cbz x0, fatal
    mov x19,x0
    address x21, functions
    mov x27,#0
bind_loop:
    address x8, names
    ldr x1,[x8,x27,lsl #3]
    mov x0,x19
    bl dlsym
    cbz x0,fatal
    str x0,[x21,x27,lsl #3]
    add x27,x27,#1
    cmp x27,#7
    b.lo bind_loop
rpc_loop:
    mov w0,#0
    address x1, request
    mov x2,#16
    bl read_exact
    cbnz w0, success
    address x8, request
    ldp w23,w25,[x8]
    ldp w26,w24,[x8,#8]
    mov w9,#0x100000
    cmp w24,w9
    b.hi fatal
    cbz w24, dispatch
    mov w0,#0
    address x1, buffer
    mov w2,w24
    bl read_exact
    cbnz w0,fatal
dispatch:
    address x8, reply
    str xzr,[x8]
    cmp w23,#1
    b.eq op_init
    cmp w23,#2
    b.eq op_connect
    cmp w23,#3
    b.eq op_read
    cmp w23,#4
    b.eq op_write
    cmp w23,#5
    b.eq op_close
    cmp w23,#6
    b.eq op_deinit
    cmp w23,#7
    b.eq op_version
    b fatal
op_init:
    cmp w24,#512
    b.hi fatal
    address x0, buffer
    strb wzr,[x0,w24,uxtw]
    ldr x8,[x21]
    blr x8
    b reply_result
op_connect:
    cmp w24,#1024
    b.hi fatal
    cmp w26,w24
    b.hs fatal
    address x0, buffer
    strb wzr,[x0,w24,uxtw]
    add x3,x0,w26,uxtw
    mov w1,w25
    mov w2,#0
    ldr x8,[x21,#8]
    blr x8
    b reply_result
op_read:
    cmp w24,#8
    b.ne fatal
    address x8, buffer
    ldp w27,w28,[x8]
    mov w9,#0x100000
    cmp w27,w9
    b.hi fatal
    mov w9,#30000
    cmp w28,w9
    b.hi fatal
    address x3, read_size
    str w27,[x3]
    mov w0,w25
    mov w1,w26
    address x2, buffer
    mov w4,w28
    ldr x8,[x21,#16]
    blr x8
    address x8, reply
    str w0,[x8]
    cbz w0, read_payload
    cmn w0,#3
    b.ne send_reply
read_payload:
    address x9, read_size
    ldr w9,[x9]
    cmp w9,w27
    b.hi fatal
    str w9,[x8,#4]
    b send_reply
op_write:
    mov w0,w25
    mov w1,w26
    address x2, buffer
    mov w3,w24
    ldr x8,[x21,#24]
    blr x8
    b reply_result
op_close:
    mov w0,w25
    ldr x8,[x21,#32]
    blr x8
    b reply_result
op_deinit:
    ldr x8,[x21,#40]
    blr x8
    b reply_result
op_version:
    ldr x8,[x21,#48]
    blr x8
reply_result:
    address x8, reply
    str w0,[x8]
send_reply:
    mov w0,w20
    address x1, reply
    mov x2,#8
    bl write_exact
    cbnz w0,fatal
    address x8, reply
    ldr w2,[x8,#4]
    cbz w2,rpc_loop
    mov w0,w20
    address x1, buffer
    bl write_exact
    cbnz w0,fatal
    b rpc_loop
success:
    mov w0,#0
    b finish
fatal:
    mov w0,#1
finish:
    ldp x19,x20,[sp,#16]
    ldp x21,x22,[sp,#32]
    ldp x23,x24,[sp,#48]
    ldp x25,x26,[sp,#64]
    ldp x27,x28,[sp,#80]
    ldp x29,x30,[sp],#96
    ret

// Blocking pipe operations; the parent imposes an absolute RPC deadline.
read_exact:
    stp x19,x20,[sp,#-48]!
    stp x21,x30,[sp,#16]
    mov w19,w0
    mov x20,x1
    mov x21,x2
read_loop:
    cbz x21,io_ok
    mov w0,w19
    mov x1,x20
    mov x2,x21
    bl read
    cmp x0,#0
    b.le io_bad
    add x20,x20,x0
    sub x21,x21,x0
    b read_loop
write_exact:
    stp x19,x20,[sp,#-48]!
    stp x21,x30,[sp,#16]
    mov w19,w0
    mov x20,x1
    mov x21,x2
write_loop:
    cbz x21,io_ok
    mov w0,w19
    mov x1,x20
    mov x2,x21
    bl write
    cmp x0,#0
    b.le io_bad
    add x20,x20,x0
    sub x21,x21,x0
    b write_loop
io_ok:
    mov w0,#0
    b io_done
io_bad:
    mov w0,#1
io_done:
    ldp x21,x30,[sp,#16]
    ldp x19,x20,[sp],#48
    ret

.section .rodata
library: .asciz "libPPCS_API.so"
n0: .asciz "PPCS_Initialize"
n1: .asciz "PPCS_ConnectByServer"
n2: .asciz "PPCS_Read"
n3: .asciz "PPCS_Write"
n4: .asciz "PPCS_ForceClose"
n5: .asciz "PPCS_DeInitialize"
n6: .asciz "PPCS_GetAPIVersion"
.section .data
.balign 8
names: .quad n0,n1,n2,n3,n4,n5,n6
structors: .zero 80
.section .bss
.balign 16
functions: .skip 56
request: .skip 16
reply: .skip 8
read_size: .skip 8
buffer: .skip 1048584
.section .tdata,"awT",%progbits
.balign 64
.section .note.GNU-stack,"",%progbits
