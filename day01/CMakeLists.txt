cmake_minimum_required(VERSION 3.28.3)
project(aoc-2026-01)
set(CMAKE_CXX_STANDARD 26)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_executable(main main.cpp)


target_compile_options(main PRIVATE -Wall -Wextra -Wpedantic -Wconversion)
