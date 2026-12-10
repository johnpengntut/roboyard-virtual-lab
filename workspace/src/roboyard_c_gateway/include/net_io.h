#ifndef ROBOYARD_NET_IO_H
#define ROBOYARD_NET_IO_H
/* Shared POSIX I/O: absolute per-operation deadline, not per-byte timeout. */
#include <errno.h>
#include <poll.h>
#include <stdint.h>
#include <stddef.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

#define REQUEST_CAP 1024
#define RESPONSE_CAP (1024u * 1024u)
#define IO_MS 5000
static inline int64_t now_ms(void)
{
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t) < 0) return -1;
    return (int64_t)t.tv_sec * 1000 + t.tv_nsec / 1000000;
}
static inline int wait_fd(int fd, short events, int64_t end)
{
    for (;;) {
        int64_t now = now_ms();
        if (now < 0) return -1;
        if (now >= end) { errno = ETIMEDOUT; return -1; }
        struct pollfd p = { .fd = fd, .events = events };
        int n = poll(&p, 1, (int)(end - now));
        if (n < 0 && errno == EINTR) continue;
        if (n < 0) return -1;
        if (n == 0) { errno = ETIMEDOUT; return -1; }
        if (p.revents & POLLNVAL) { errno = EBADF; return -1; }
        return 0; /* recv/send/getsockopt reports EOF or error. */
    }
}
static inline int send_all(int fd, const char *s, size_t len, int64_t end)
{
    while (len) {
        if (wait_fd(fd, POLLOUT, end) < 0) return -1;
        ssize_t n = send(fd, s, len, MSG_NOSIGNAL | MSG_DONTWAIT);
        if (n < 0 && (errno == EINTR || errno == EAGAIN || errno == EWOULDBLOCK)) continue;
        if (n <= 0) return -1;
        s += n; len -= (size_t)n;
    }
    return 0;
}
static inline ssize_t recv_some(int fd, char *s, size_t len, int64_t end)
{
    for (;;) {
        if (wait_fd(fd, POLLIN, end) < 0) return -1;
        ssize_t n = recv(fd, s, len, MSG_DONTWAIT);
        if (n < 0 && (errno == EINTR || errno == EAGAIN || errno == EWOULDBLOCK)) continue;
        return n;
    }
}
static inline int recv_line(int fd, char *s, size_t cap, int64_t end)
{
    size_t n = 0;
    for (;;) {
        char c;
        if (recv_some(fd, &c, 1, end) != 1) return -1;
        if (c == '\n') { s[n] = '\0'; return 0; }
        if ((unsigned char)c < 32 || (unsigned char)c > 126 || n + 1 >= cap) {
            errno = EPROTO; return -1;
        }
        s[n++] = c;
    }
}
#endif
