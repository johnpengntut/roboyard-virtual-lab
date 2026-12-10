/* No ROS headers or libraries. HOST is resolved through DNS (Docker DNS in lab). */
#include <fcntl.h>
#include <netdb.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "net_io.h"

static int connect_to(const char *host, const char *port)
{
    struct addrinfo hints = { .ai_family = AF_UNSPEC, .ai_socktype = SOCK_STREAM };
    struct addrinfo *list = NULL;
    int err = getaddrinfo(host, port, &hints, &list);
    if (err) { fprintf(stderr, "%s\n", gai_strerror(err)); return -1; }
    int fd = -1;
    int64_t end = now_ms() + IO_MS;
    for (struct addrinfo *p = list; p && now_ms() < end; p = p->ai_next) {
        fd = socket(p->ai_family, p->ai_socktype, p->ai_protocol);
        if (fd < 0) continue;
        int flags = fcntl(fd, F_GETFL);
        if (flags >= 0 && fcntl(fd, F_SETFL, flags | O_NONBLOCK) == 0) {
            if (connect(fd, p->ai_addr, p->ai_addrlen) == 0) break;
            if (errno == EINPROGRESS && wait_fd(fd, POLLOUT, end) == 0) {
                int error = 0; socklen_t len = sizeof(error);
                if (getsockopt(fd, SOL_SOCKET, SO_ERROR, &error, &len) == 0 && error == 0) break;
            }
        }
        close(fd); fd = -1;
    }
    freeaddrinfo(list);
    return fd;
}
int main(int argc, char **argv)
{
    if (argc != 4) { fprintf(stderr, "Usage: %s HOST PORT COMMAND\n", argv[0]); return EXIT_FAILURE; }
    char req[REQUEST_CAP];
    int n = snprintf(req, sizeof(req), "%s\n", argv[3]);
    if (n < 2 || (size_t)n >= sizeof(req)) return EXIT_FAILURE;
    for (int i = 0; i < n - 1; ++i) if ((unsigned char)req[i] < 32 || (unsigned char)req[i] > 126) return EXIT_FAILURE;
    int fd = connect_to(argv[1], argv[2]);
    if (fd < 0) { fprintf(stderr, "TCP connection failed\n"); return EXIT_FAILURE; }
    int result = EXIT_FAILURE;
    int64_t end = now_ms() + IO_MS;
    if (send_all(fd, req, (size_t)n, end) < 0) { perror("send"); goto done; }
    char header[REQUEST_CAP];
    end = now_ms() + IO_MS;
    if (recv_line(fd, header, sizeof(header), end) < 0) { perror("response header"); goto done; }
    if (strncmp(header, "OK ", 3) != 0) { fprintf(stderr, "%s\n", header); goto done; }
    char *tail = NULL;
    errno = 0;
    unsigned long expected = strtoul(header + 3, &tail, 10);
    if (errno || tail == header + 3 || *tail || expected > RESPONSE_CAP) goto done;
    size_t total = 0;
    char buf[4096];
    for (;;) {
        ssize_t len = recv_some(fd, buf, sizeof(buf), end);
        if (len < 0) { perror("recv"); break; }
        if (len == 0) { result = total == expected && fflush(stdout) == 0 ? EXIT_SUCCESS : EXIT_FAILURE; break; }
        total += (size_t)len;
        if (total > expected || fwrite(buf, 1, (size_t)len, stdout) != (size_t)len) break;
    }
done:
    close(fd);
    return result;
}
