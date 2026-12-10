#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
#include <string.h>

#include <rcl/rcl.h>
#include <rcl/graph.h>
#include <rcl/error_handling.h>
#include <rmw/types.h>

static bool check_ret(rcl_ret_t ret, const char *operation)
{
    if (ret == RCL_RET_OK) {
        return true;
    }

    fprintf(stderr, "%s: %s\n",
            operation, rcl_get_error_string().str);

    rcl_reset_error();
    return false;
}

static const char *reliability_name(
    rmw_qos_reliability_policy_t value)
{
    switch (value) {
        case RMW_QOS_POLICY_RELIABILITY_RELIABLE:
            return "RELIABLE";

        case RMW_QOS_POLICY_RELIABILITY_BEST_EFFORT:
            return "BEST_EFFORT";

        case RMW_QOS_POLICY_RELIABILITY_SYSTEM_DEFAULT:
            return "SYSTEM_DEFAULT";

        default:
            return "UNKNOWN";
    }
}

static const char *durability_name(
    rmw_qos_durability_policy_t value)
{
    switch (value) {
        case RMW_QOS_POLICY_DURABILITY_TRANSIENT_LOCAL:
            return "TRANSIENT_LOCAL";

        case RMW_QOS_POLICY_DURABILITY_VOLATILE:
            return "VOLATILE";

        case RMW_QOS_POLICY_DURABILITY_SYSTEM_DEFAULT:
            return "SYSTEM_DEFAULT";

        default:
            return "UNKNOWN";
    }
}

static const char *history_name(
    rmw_qos_history_policy_t value)
{
    switch (value) {
        case RMW_QOS_POLICY_HISTORY_KEEP_LAST:
            return "KEEP_LAST";

        case RMW_QOS_POLICY_HISTORY_KEEP_ALL:
            return "KEEP_ALL";

        case RMW_QOS_POLICY_HISTORY_SYSTEM_DEFAULT:
            return "SYSTEM_DEFAULT";

        default:
            return "UNKNOWN";
    }
}

static void print_endpoint(
    const rmw_topic_endpoint_info_t *ep,
    const char *role,
    const char *topic,
    bool graph_mode)
{
    const rmw_qos_profile_t *qos = &ep->qos_profile;

    const char *ns = ep->node_namespace;
    const char *separator =
        strcmp(ns, "/") == 0 ? "" : "/";

    if (graph_mode) {
        printf("%s\t%s%s%s\t%s\t%s\t%s\t%s\t%s\t%zu\n",
               role,
               ns,
               separator,
               ep->node_name,
               topic,
               ep->topic_type,
               reliability_name(qos->reliability),
               durability_name(qos->durability),
               history_name(qos->history),
               qos->depth);

        return;
    }

    printf("\n  Node: %s%s%s\n",
           ns, separator, ep->node_name);

    printf("  Role: %s\n", role);

    printf("  Type: %s\n", ep->topic_type);

    printf("  Reliability: %s\n",
           reliability_name(qos->reliability));

    printf("  Durability: %s\n",
           durability_name(qos->durability));

    printf("  History: %s\n",
           history_name(qos->history));

    printf("  Depth: %zu\n", qos->depth);
}

static bool inspect_topic(
    const rcl_node_t *node,
    rcl_allocator_t *allocator,
    const char *topic,
    bool graph_mode)
{
    rcl_topic_endpoint_info_array_t publishers =
        rcl_get_zero_initialized_topic_endpoint_info_array();

    rcl_topic_endpoint_info_array_t subscribers =
        rcl_get_zero_initialized_topic_endpoint_info_array();

    bool ok = false;

    if (!check_ret(
            rcl_get_publishers_info_by_topic(
                node, allocator, topic,
                false, &publishers),
            "get publishers")) {
        goto cleanup;
    }

    if (!check_ret(
            rcl_get_subscriptions_info_by_topic(
                node, allocator, topic,
                false, &subscribers),
            "get subscribers")) {
        goto cleanup;
    }

    if (!graph_mode) {
        printf("\n==============================\n");
        printf("TOPIC: %s\n", topic);
        printf("==============================\n");

        printf("\nPublisher count: %zu\n",
               publishers.size);
    }

    for (size_t i = 0; i < publishers.size; i++) {
        print_endpoint(
            &publishers.info_array[i],
            "PUB", topic, graph_mode);
    }

    if (!graph_mode) {
        printf("\nSubscriber count: %zu\n",
               subscribers.size);
    }

    for (size_t i = 0; i < subscribers.size; i++) {
        print_endpoint(
            &subscribers.info_array[i],
            "SUB", topic, graph_mode);
    }

    ok = true;

cleanup:
    if (rcl_topic_endpoint_info_array_fini(
            &publishers, allocator) != RMW_RET_OK) {
        fprintf(stderr, "Publisher cleanup failed\n");
        ok = false;
    }

    if (rcl_topic_endpoint_info_array_fini(
            &subscribers, allocator) != RMW_RET_OK) {
        fprintf(stderr, "Subscriber cleanup failed\n");
        ok = false;
    }

    return ok;
}

static bool inspect_all(
    const rcl_node_t *node,
    rcl_allocator_t *allocator,
    bool graph_mode)
{
    rcl_names_and_types_t topics =
        rcl_get_zero_initialized_names_and_types();

    bool ok = check_ret(
        rcl_get_topic_names_and_types(
            node, allocator, false, &topics),
        "get topic names");

    if (ok) {
        if (graph_mode) {
            printf("role\tnode\ttopic\ttype\t"
                   "reliability\tdurability\thistory\tdepth\n");
        }

        for (size_t i = 0; i < topics.names.size; i++) {

            if (!inspect_topic(
                    node,
                    allocator,
                    topics.names.data[i],
                    graph_mode)) {

                ok = false;
            }
        }
    }

    if (!check_ret(
            rcl_names_and_types_fini(&topics),
            "topic cleanup")) {
        ok = false;
    }

    return ok;
}

int main(int argc, char **argv)
{
    const char *mode =
        argc > 1 ? argv[1] : "/odom";

    if (argc > 2 ||
        (mode[0] != '/' &&
         strcmp(mode, "all") != 0 &&
         strcmp(mode, "graph") != 0)) {

        fprintf(stderr,
            "Usage: %s [/topic|all|graph]\n",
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
    bool found = false;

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
                "roboyard_endpoint_explorer",
                "/",
                &context,
                &node_options),
            "node init")) {

        goto cleanup_context;
    }

    if (!check_ret(
            rcl_wait_for_publishers(
                &node,
                &allocator,
                "/odom",
                1,
                10000000000LL,
                &found),
            "discovery wait")) {

        goto cleanup_node;
    }

    if (!found) {
        fprintf(stderr,
                "RoboYard /odom not discovered\n");

        goto cleanup_node;
    }

    if (strcmp(mode, "all") == 0 ||
        strcmp(mode, "graph") == 0) {

        ok = inspect_all(
            &node,
            &allocator,
            strcmp(mode, "graph") == 0);

    } else {
        ok = inspect_topic(
            &node,
            &allocator,
            mode,
            false);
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
            "shutdown")) {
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
