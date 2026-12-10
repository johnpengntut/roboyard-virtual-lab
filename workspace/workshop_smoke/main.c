#include <stdio.h>
#include <stdlib.h>

#include <rcl/rcl.h>
#include <rcl/error_handling.h>

int main(void)
{
    rcl_allocator_t allocator =
        rcl_get_default_allocator();

    rcl_init_options_t options =
        rcl_get_zero_initialized_init_options();

    rcl_context_t context =
        rcl_get_zero_initialized_context();

    rcl_node_t node =
        rcl_get_zero_initialized_node();

    int result = EXIT_FAILURE;

    if (rcl_init_options_init(
            &options, allocator) != RCL_RET_OK) {
        return EXIT_FAILURE;
    }

    if (rcl_init(
            0, NULL, &options,
            &context) != RCL_RET_OK) {
        fprintf(stderr, "Context init failed\n");
        goto cleanup_options;
    }

    rcl_node_options_t node_options =
        rcl_node_get_default_options();

    if (rcl_node_init(
            &node,
            "c_smoke_test",
            "/",
            &context,
            &node_options) != RCL_RET_OK) {
        fprintf(stderr, "Node init failed\n");
        goto cleanup_context;
    }

    printf("ROS2 C Node: %s\n",
           rcl_node_get_name(&node));

    printf("ROS2 C API: PASS\n");

    result = EXIT_SUCCESS;

    if (rcl_node_fini(&node) != RCL_RET_OK) {
        result = EXIT_FAILURE;
    }

cleanup_context:
    if (rcl_shutdown(&context) != RCL_RET_OK) {
        result = EXIT_FAILURE;
    }

    if (rcl_context_fini(&context) != RCL_RET_OK) {
        result = EXIT_FAILURE;
    }

cleanup_options:
    if (rcl_init_options_fini(&options)
            != RCL_RET_OK) {
        result = EXIT_FAILURE;
    }

    return result;
}
