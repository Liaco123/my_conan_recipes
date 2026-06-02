cmake_minimum_required(VERSION 3.22.1)
project(test_package CXX)

# Find Conan's package flexiv_rdk
find_package(flexiv_rdk REQUIRED)

add_executable(example src/example.cpp)
target_link_libraries(example PRIVATE flexiv_rdk::flexiv_rdk)
