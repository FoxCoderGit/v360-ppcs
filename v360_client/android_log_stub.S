// Disable optional Android logging without importing Android system services.
.text
.global __android_log_print
.type __android_log_print,%function
__android_log_print:
    mov w0, #0
    ret
.global __android_log_write
.type __android_log_write,%function
__android_log_write:
    mov w0, #0
    ret
.section .note.GNU-stack,"",%progbits
