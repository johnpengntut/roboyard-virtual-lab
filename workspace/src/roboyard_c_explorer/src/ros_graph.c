#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
#include <string.h>
#include <time.h>

#include <rcl/rcl.h>
#include <rcl/graph.h>
#include <rcl/error_handling.h>
#include <rcutils/types/string_array.h>

static void print_error(const char *operation)
{
    fprintf(stderr, "%s: %s\n",
            operation,
            rcl_get_error_string().str);

    rcl_reset_error();
}

static bool check_ret(
    rcl_ret_t ret,
    const char *operation)
{
    if (ret != RCL_RET_OK) {
        print_error(operation);
        return false;
    }

    return true;
}

static bool list_nodes(
    const rcl_node_t *node,
    rcl_allocator_t allocator)
{
    rcutils_string_array_t names =
        rcutils_get_zero_initialized_string_array();

    rcutils_string_array_t namespaces =
        rcutils_get_zero_initialized_string_array();

    bool ok = check_ret(
        rcl_get_node_names(
            node, allocator,
            &names, &namespaces),
        "rcl_get_node_names");

    if (ok) {
        printf("\n=== ROS2 NODES ===\n");
        printf("Count: %zu\n\n", names.size);

        for (size_t i = 0; i < names.size; i++) {
            const char *ns = namespaces.data[i];

            printf("%s%s%s\n",
                   ns,
                   strcmp(ns, "/") == 0 ? "" : "/",
                   names.data[i]);
        }
    }

    if (rcutils_string_array_fini(&names)
            != RCUTILS_RET_OK) {
        ok = false;
    }

    if (rcutils_string_array_fini(&namespaces)
            != RCUTILS_RET_OK) {
        ok = false;
    }

    return ok;
}

static bool list_interfaces(
    const rcl_node_t *node,
    rcl_allocator_t *allocator,
    bool services)
{
    rcl_names_and_types_t data =
        rcl_get_zero_initialized_names_and_types();

    rcl_ret_t ret;

    if (services) {
        ret = rcl_get_service_names_and_types(
            node, allocator, &data);
    } else {
        ret = rcl_get_topic_names_and_types(
            node, allocator, false, &data);
    }

    bool ok = check_ret(ret,
        services ? "get services" : "get topics");

    if (ok) {
        printf("\n=== ROS2 %s ===\n",
               services ? "SERVICES" : "TOPICS");

        printf("Count: %zu\n\n", data.names.size);

        for (size_t i = 0; i < data.names.size; i++) {
            printf("%s\n", data.names.data[i]);

            for (size_t j = 0;
                 j < data.types[i].size;
                 j++) {

                printf("  Type: %s\n",
                       data.types[i].data[j]);
            }
        }
    }

    if (!check_ret(
            rcl_names_and_types_fini(&data),
            "names and types cleanup")) {
        ok = false;
    }

    return ok;
}

static bool wait_for_discovery(
    const rcl_node_t *node,
    rcl_allocator_t *allocator)
{
    /*
     * RoboYard readiness condition:
     * at least one /odom publisher.
     *
     * Maximum wait: 10 seconds.
     */

    bool found = false;

    rcl_ret_t ret = rcl_wait_for_publishers(
        node,
        allocator,
        "/odom",
        1,
        10000000000LL,
        &found
    );

    if (!check_ret(ret, "discovery wait")) {
        return false;
    }

    return found;
}

int main(int argc, char **argv)
{
    const char *mode =
        argc > 1 ? argv[1] : "all";

    if (argc > 2 ||
        (strcmp(mode, "nodes") != 0 &&
         strcmp(mode, "topics") != 0 &&
         strcmp(mode, "services") != 0 &&
         strcmp(mode, "all") != 0)) {

        fprintf(stderr,
            "Usage: %s [nodes|topics|services|all]\n",
            argv[0]);

        return EXIT_FAILURE;
    }

    rcl_allocator_t allocator =
        rcl_get_default_allocator();

    rcl_init_options_t options =
        rcl_get_zero_initialized_init_options();

    rcl_context_t context =
        rcl_get_zero_initialized_context();

    rcl_node_t node =
        rcl_get_zero_initialized_node();

    bool ok = false;

    if (!check_ret(
            rcl_init_options_init(
                &options, allocator),
            "init options")) {
        return EXIT_FAILURE;
    }

    if (!check_ret(
            rcl_init(0, NULL, &options, &context),
            "rcl_init")) {
        goto cleanup_options;
    }

    rcl_node_options_t node_options =
        rcl_node_get_default_options();

    if (!check_ret(
            rcl_node_init(
                &node,
                "roboyard_c_explorer",
                "/",
                &context,
                &node_options),
            "rcl_node_init")) {
        goto cleanup_context;
    }

    printf("=== RoboYard C Graph Explorer ===\n");
    printf("Mode: %s\n", mode);
    printf("Waiting for RoboYard discovery...\n");

    if (!wait_for_discovery(&node, &allocator)) {
        fprintf(stderr,
            "Discovery incomplete: /odom not found\n");
        goto cleanup_node;
    }

    printf("RoboYard odom publisher discovered.\n");

    ok = true;

    if (strcmp(mode, "nodes") == 0 ||
        strcmp(mode, "all") == 0) {
        if (!list_nodes(&node, allocator)) {
            ok = false;
        }
    }

    if (strcmp(mode, "topics") == 0 ||
        strcmp(mode, "all") == 0) {
        if (!list_interfaces(
                &node, &allocator, false)) {
            ok = false;
        }
    }

    if (strcmp(mode, "services") == 0 ||
        strcmp(mode, "all") == 0) {
        if (!list_interfaces(
                &node, &allocator, true)) {
            ok = false;
        }
    }

cleanup_node:
    if (!check_ret(
            rcl_node_fini(&node),
            "node cleanup")) {
        ok = false;
    }

cleanup_context:
    if (!check_ret(
            rcl_shutdown(&context),
            "rcl_shutdown")) {
        ok = false;
    }

    if (!check_ret(
            rcl_context_fini(&context),
            "context cleanup")) {
        ok = false;
    }

cleanup_options:
    if (!check_ret(
            rcl_init_options_fini(&options),
            "options cleanup")) {
        ok = false;
    }

    return ok ? EXIT_SUCCESS : EXIT_FAILURE;
}
