cmake_minimum_required(VERSION 3.16)
project(dow_libs LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

enable_testing()

add_subdirectory(dow_vehicle_api)
add_subdirectory(dow_traffic_logic)
