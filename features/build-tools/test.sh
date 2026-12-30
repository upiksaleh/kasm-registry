#!/bin/bash
profile <<'CHECK'
printf '%s\n' '#include <stdio.h>' 'int main(void) { printf("%d\n", 6 * 7); }' > answer.c
printf '%s\n' 'cmake_minimum_required(VERSION 3.20)' 'project(answer C)' 'add_executable(answer answer.c)' > CMakeLists.txt
cmake -B build
make -C build
[[ $(build/answer) == 42 ]]
pkg-config --version
CHECK
