#include <stdio.h>
#include <stdarg.h>
void fmi_logger(void *env, const char *instance, int status, const char *category, const char *message, ...) {
    (void)env; (void)status;
    fprintf(stderr, "FMU %s [%s]: ", instance ? instance : "?", category ? category : "?");
    va_list args; va_start(args, message); vfprintf(stderr, message, args); va_end(args); fputc('\n', stderr);
}
