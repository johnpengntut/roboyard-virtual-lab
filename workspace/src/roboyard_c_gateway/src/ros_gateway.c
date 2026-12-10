/* One TCP connection, one LF-terminated request, one response, then EOF. */
#include <arpa/inet.h>
#include <netinet/in.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "net_io.h"
#include "graph_api.h"

#define PORT 9001
static volatile sig_atomic_t stopping;
static void stop_signal(int sig) { (void)sig; stopping = 1; }
static void reply(int fd, const char *status, const char *body, size_t size)
{
    int64_t end = now_ms() + IO_MS;
    if (send_all(fd, status, strlen(status), end) == 0 && size)
        (void)send_all(fd, body, size, end);
}
static void success(int fd, const char *body, size_t size)
{
    char header[64];
    int n = snprintf(header, sizeof(header), "OK %zu\n", size);
    if (n > 0 && (size_t)n < sizeof(header)) reply(fd, header, body, size);
}
static void serve(int fd)
{
    char cmd[REQUEST_CAP];
    if (recv_line(fd, cmd, sizeof(cmd), now_ms() + IO_MS) < 0) {
        reply(fd, "ERR invalid request\n", NULL, 0); return;
    }
    if (strcmp(cmd, "PING") == 0) { success(fd, "PONG\n", 5); return; }
    if (strcmp(cmd, "NODES") && strcmp(cmd, "TOPICS") && strcmp(cmd, "TOPIC /cmd_vel") && strcmp(cmd, "TOPIC /map")) {
        reply(fd, "ERR supported: PING, NODES, TOPICS, TOPIC /cmd_vel, TOPIC /map\n", NULL, 0); return;
    }
    /* Keep the entire small graph snapshot before sending a success header. */
    char *body = NULL;
    size_t size = 0;
    FILE *out = open_memstream(&body, &size);
    if (!out) { reply(fd, "ERR allocation\n", NULL, 0); return; }
    bool ok = graph_query(out, cmd);
    if (ferror(out)) ok = false;
    if (fclose(out) != 0) ok = false;
    if (ok && size <= RESPONSE_CAP) success(fd, body, size);
    else reply(fd, "ERR graph query failed or too large\n", NULL, 0);
    free(body);
}
int main(void)
{
    struct sigaction sa = { .sa_handler = stop_signal };
    sigemptyset(&sa.sa_mask);
    if (sigaction(SIGINT, &sa, NULL) || sigaction(SIGTERM, &sa, NULL)) { perror("sigaction"); return EXIT_FAILURE; }
    if (!graph_start()) return EXIT_FAILURE;
    int result = EXIT_FAILURE;
    int fd = socket(AF_INET, SOCK_STREAM, 0);
    if (fd < 0) { perror("socket"); goto done; }
    int reuse = 1;
    struct sockaddr_in address = { .sin_family = AF_INET, .sin_port = htons(PORT), .sin_addr.s_addr = htonl(INADDR_ANY) };
    if (setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &reuse, sizeof(reuse)) < 0 ||
        bind(fd, (struct sockaddr *)&address, sizeof(address)) < 0 || listen(fd, 8) < 0) {
        perror("listen setup"); goto close_server;
    }
    printf("GATEWAY READY port=%d (read-only)\n", PORT); fflush(stdout);
    result = EXIT_SUCCESS;
    while (!stopping) {
        struct pollfd p = { .fd = fd, .events = POLLIN };
        int n = poll(&p, 1, 250);
        if (n < 0 && errno == EINTR) continue;
        if (n < 0) { perror("poll"); result = EXIT_FAILURE; break; }
        if (!n || stopping) continue;
        if (!(p.revents & POLLIN)) { result = EXIT_FAILURE; break; }
        int client = accept(fd, NULL, NULL);
        if (client < 0 && errno == EINTR) continue;
        if (client < 0) { perror("accept"); result = EXIT_FAILURE; break; }
        serve(client);
        close(client);
    }
close_server:
    close(fd);
done:
    if (!graph_stop()) result = EXIT_FAILURE;
    return result;
}
