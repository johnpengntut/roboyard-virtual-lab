cmake_minimum_required(VERSION 3.16)

project(roboyard_c_explorer LANGUAGES C)

find_package(ament_cmake REQUIRED)
find_package(rcl REQUIRED)
find_package(rcutils REQUIRED)

add_executable(ros_graph src/ros_graph.c)

set_target_properties(ros_graph PROPERTIES
    C_STANDARD 11
    C_STANDARD_REQUIRED YES
    C_EXTENSIONS NO
)

target_compile_definitions(ros_graph PRIVATE
    _POSIX_C_SOURCE=200809L
)

target_compile_options(ros_graph PRIVATE
    -Wall
    -Wextra
    -Wpedantic
    -Werror
)

ament_target_dependencies(ros_graph
    rcl
    rcutils
)

install(TARGETS ros_graph
    DESTINATION lib/${PROJECT_NAME}
)


find_package(rmw REQUIRED)

add_executable(ros_endpoints src/ros_endpoints.c)

set_target_properties(ros_endpoints PROPERTIES
    C_STANDARD 11
    C_STANDARD_REQUIRED YES
    C_EXTENSIONS NO
)

target_compile_definitions(ros_endpoints PRIVATE
    _POSIX_C_SOURCE=200809L
)

target_compile_options(ros_endpoints PRIVATE
    -Wall
    -Wextra
    -Wpedantic
    -Werror
)

ament_target_dependencies(ros_endpoints
    rcl
    rcutils
    rmw
)

install(TARGETS ros_endpoints
    DESTINATION lib/${PROJECT_NAME}
)

ament_package()
