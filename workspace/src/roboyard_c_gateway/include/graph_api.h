#ifndef ROBOYARD_GRAPH_API_H
#define ROBOYARD_GRAPH_API_H
#include <stdbool.h>
#include <stdio.h>
/* All calls are made on the same thread. No ROS API in the TCP transport. */
bool graph_start(void);
bool graph_query(FILE *out, const char *command);
bool graph_stop(void);
#endif
