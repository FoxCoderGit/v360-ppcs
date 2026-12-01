// Minimal Android ARM64 loader probe; no account/camera network operations.
.section .text
.global _start
.type _start,%function
_start:
    mov x29, #0
    mov x30, #0
    mov x0, sp
    mov x1, #0
    adrp x2, main
    add x2, x2, :lo12:main
    adrp x3, structors
    add x3, x3, :lo12:structors
    b __libc_init

.global main
.type main,%function
main:
    stp x29, x30, [sp, #-32]!
    stp x19, x20, [sp, #16]
    mov x29, sp
    adrp x0, library
    add x0, x0, :lo12:library
    mov x1, #2
    bl dlopen
    cbz x0, load_failed
    mov x19, x0
    adrp x1, symbol
    add x1, x1, :lo12:symbol
    bl dlsym
    cbz x0, load_failed
    blr x0
    mov w1, w0
    adrp x0, success
    add x0, x0, :lo12:success
    bl printf
    mov x0, x19
    bl dlclose
    mov w0, #0
    b done
load_failed:
    bl dlerror
    mov x1, x0
    adrp x0, failure
    add x0, x0, :lo12:failure
    bl printf
    mov w0, #1
done:
    ldp x19, x20, [sp, #16]
    ldp x29, x30, [sp], #32
    ret

.section .rodata
library: .asciz "libPPCS_API.so"
symbol: .asciz "PPCS_GetAPIVersion"
success: .asciz "PPCS_RUNTIME_OK version_raw=%u\n"
failure: .asciz "PPCS_RUNTIME_FAILED %s\n"
.section .data
.balign 8
structors: .zero 80
.section .tdata,"awT",%progbits
.balign 64
.section .note.GNU-stack,"",%progbits
