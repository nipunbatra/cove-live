// Private socketpair inherited from the user-session service. No listener.
#include <errno.h>
#include <stdint.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/socket.h>
#ifdef __GLIBC__
#include <malloc.h>
#endif
#include <string.h>
static int transfer(int fd, void *data, size_t n, int writing) {
    unsigned char *p = data;
    while (n) {
        ssize_t step = writing ? send(fd,p,n,MSG_NOSIGNAL) : read(fd,p,n);
        if (step < 0 && errno == EINTR) continue;
        if (step <= 0) return 0;
        n -= step;
        p += step;
    }
    return 1;
}
uint32_t cove_exchange(const uint8_t *query, size_t count, uint8_t *dst, size_t capacity) {
    // Return free pages after initialization or a burst of panel updates. Never trim on input.
    if (count == 15 && !memcmp(query, "release-scratch", 15)) {
#ifdef __GLIBC__
        malloc_trim(0);
#endif
        return 0;
    }
    const char *port = getenv("COVE_SESSION_FD");
    if (!port || count > 65536) return 0;
    int fd = atoi(port);
    uint32_t n = (uint32_t)count;
    if (fd < 3 || !transfer(fd,&n,4,1) || !transfer(fd,(void*)query,n,1)
        || !transfer(fd,&n,4,0) || n > capacity || !transfer(fd,dst,n,0)) return 0;
    return n;
}
