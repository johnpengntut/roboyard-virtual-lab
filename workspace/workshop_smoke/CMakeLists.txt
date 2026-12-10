cmake_minimum_required(VERSION 3.16)

project(roboyard_c_smoke LANGUAGES C)

find_package(ament_cmake REQUIRED)
find_package(rcl REQUIRED)

add_executable(ros_c_smoke main.c)

set_target_properties(ros_c_smoke PROPERTIES
    C_STANDARD 11
    C_STANDARD_REQUIRED YES
)

target_compile_options(ros_c_smoke PRIVATE
    -Wall
    -Wextra
    -Wpedantic
)

ament_target_dependencies(ros_c_smoke rcl)
