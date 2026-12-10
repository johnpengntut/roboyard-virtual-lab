/* Minimal read-only adapter: same Jazzy rcl APIs as ros_graph/ros_endpoints. */
#include <string.h>
#include <rcl/rcl.h>
#include <rcl/graph.h>
#include <rcl/error_handling.h>
#include <rcutils/types/string_array.h>
#include <rmw/types.h>
#include "graph_api.h"

static rcl_allocator_t alloc;
static rcl_init_options_t options;
static rcl_context_t context;
static rcl_node_t node;
static bool options_ok, context_ok, node_ok;

static bool check(rcl_ret_t ret, const char *what)
{
    if (ret == RCL_RET_OK) return true;
    fprintf(stderr, "%s: %s\n", what, rcl_get_error_string().str);
    rcl_reset_error();
    return false;
}
bool graph_stop(void)
{
    bool ok = true;
    if (node_ok) { if (!check(rcl_node_fini(&node), "node fini")) ok = false; node_ok = false; }
    if (context_ok) {
        if (!check(rcl_shutdown(&context), "shutdown")) ok = false;
        if (!check(rcl_context_fini(&context), "context fini")) ok = false;
        context_ok = false;
    }
    if (options_ok) { if (!check(rcl_init_options_fini(&options), "options fini")) ok = false; options_ok = false; }
    return ok;
}
bool graph_start(void)
{
    alloc = rcl_get_default_allocator();
    options = rcl_get_zero_initialized_init_options();
    context = rcl_get_zero_initialized_context();
    node = rcl_get_zero_initialized_node();
    if (!check(rcl_init_options_init(&options, alloc), "options init")) return false;
    options_ok = true;
    if (!check(rcl_init(0, NULL, &options, &context), "rcl init")) goto fail;
    context_ok = true;
    rcl_node_options_t opts = rcl_node_get_default_options();
    if (!check(rcl_node_init(&node, "roboyard_tcp_gateway", "/", &context, &opts), "node init")) goto fail;
    node_ok = true;
    bool found = false;
    if (!check(rcl_wait_for_publishers(&node, &alloc, "/odom", 1, 10000000000LL, &found), "discovery wait") || !found) {
        fprintf(stderr, "RoboYard /odom publisher not discovered\n");
        goto fail;
    }
    return true;
fail:
    (void)graph_stop();
    return false;
}
static bool nodes(FILE *out)
{
    rcutils_string_array_t names = rcutils_get_zero_initialized_string_array();
    rcutils_string_array_t ns = rcutils_get_zero_initialized_string_array();
    bool ok = check(rcl_get_node_names(&node, alloc, &names, &ns), "get nodes");
    if (ok && names.size == ns.size) {
        for (size_t i = 0; i < names.size; ++i)
            fprintf(out, "%s%s%s\n", ns.data[i], strcmp(ns.data[i], "/") ? "/" : "", names.data[i]);
    } else ok = false;
    if (rcutils_string_array_fini(&names) != RCUTILS_RET_OK) ok = false;
    if (rcutils_string_array_fini(&ns) != RCUTILS_RET_OK) ok = false;
    return ok;
}
static bool topics(FILE *out)
{
    rcl_names_and_types_t d = rcl_get_zero_initialized_names_and_types();
    bool ok = check(rcl_get_topic_names_and_types(&node, &alloc, false, &d), "get topics");
    if (ok) for (size_t i = 0; i < d.names.size; ++i)
        for (size_t j = 0; j < d.types[i].size; ++j)
            fprintf(out, "%s\t%s\n", d.names.data[i], d.types[i].data[j]);
    if (!check(rcl_names_and_types_fini(&d), "topics fini")) ok = false;
    return ok;
}
static const char *reliability(rmw_qos_reliability_policy_t v)
{
    switch (v) {
    case RMW_QOS_POLICY_RELIABILITY_RELIABLE: return "RELIABLE";
    case RMW_QOS_POLICY_RELIABILITY_BEST_EFFORT: return "BEST_EFFORT";
    case RMW_QOS_POLICY_RELIABILITY_SYSTEM_DEFAULT: return "SYSTEM_DEFAULT";
    default: return "UNKNOWN";
    }
}
static const char *durability(rmw_qos_durability_policy_t v)
{
    switch (v) {
    case RMW_QOS_POLICY_DURABILITY_TRANSIENT_LOCAL: return "TRANSIENT_LOCAL";
    case RMW_QOS_POLICY_DURABILITY_VOLATILE: return "VOLATILE";
    case RMW_QOS_POLICY_DURABILITY_SYSTEM_DEFAULT: return "SYSTEM_DEFAULT";
    default: return "UNKNOWN";
    }
}
static void endpoint(FILE *out, const rmw_topic_endpoint_info_t *e, const char *role)
{
    fprintf(out, "%s\t%s%s%s\t%s\t%s\t%s\n", role, e->node_namespace,
        strcmp(e->node_namespace, "/") ? "/" : "", e->node_name, e->topic_type,
        reliability(e->qos_profile.reliability), durability(e->qos_profile.durability));
}
static bool topic(FILE *out, const char *name)
{
    rcl_topic_endpoint_info_array_t p = rcl_get_zero_initialized_topic_endpoint_info_array();
    rcl_topic_endpoint_info_array_t s = rcl_get_zero_initialized_topic_endpoint_info_array();
    bool ok = check(rcl_get_publishers_info_by_topic(&node, &alloc, name, false, &p), "get publishers");
    if (ok) ok = check(rcl_get_subscriptions_info_by_topic(&node, &alloc, name, false, &s), "get subscribers");
    if (ok) {
        fprintf(out, "TOPIC: %s\nPublisher count: %zu\nSubscriber count: %zu\n", name, p.size, s.size);
        fprintf(out, "role\tnode\ttype\treliability\tdurability\n");
        for (size_t i = 0; i < p.size; ++i) endpoint(out, &p.info_array[i], "PUB");
        for (size_t i = 0; i < s.size; ++i) endpoint(out, &s.info_array[i], "SUB");
    }
    if (rcl_topic_endpoint_info_array_fini(&p, &alloc) != RMW_RET_OK) ok = false;
    if (rcl_topic_endpoint_info_array_fini(&s, &alloc) != RMW_RET_OK) ok = false;
    return ok;
}
bool graph_query(FILE *out, const char *cmd)
{
    if (strcmp(cmd, "NODES") == 0) return nodes(out);
    if (strcmp(cmd, "TOPICS") == 0) return topics(out);
    if (strncmp(cmd, "TOPIC /", 7) == 0) return topic(out, cmd + 6);
    return false;
}
