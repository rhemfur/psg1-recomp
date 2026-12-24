cmake_minimum_required(VERSION 3.20)
project(psg1_recomp LANGUAGES C CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# PS2Recomp vector paths need SSE4.1/AVX on the host
if(NOT MSVC)
    add_compile_options(-msse4.1 -mavx)
endif()

set(PS2RECOMP_DIR "C:/DEV/PS2Recomp" CACHE PATH "PS2Recomp checkout")

# Only the runtime is needed here; the tools are built from the PS2Recomp checkout itself
set(PS2X_BUILD_RECOMP OFF CACHE BOOL "" FORCE)
set(PS2X_BUILD_ANALYZER OFF CACHE BOOL "" FORCE)
set(PS2X_BUILD_TEST OFF CACHE BOOL "" FORCE)
set(PS2X_BUILD_STUDIO OFF CACHE BOOL "" FORCE)
# src/game_override.cpp renders the interlaced fields at full height
set(PS2X_GS_EXTENDED_VRAM ON CACHE BOOL "" FORCE)
include(${PS2RECOMP_DIR}/ps2xRuntime/cmake/ReleaseMode.cmake)

add_subdirectory(${PS2RECOMP_DIR} ps2recomp EXCLUDE_FROM_ALL)

# Output of ps2_recomp (config/psg1.toml)
file(GLOB PSG1_GENERATED_SRC CONFIGURE_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/generated/*.cpp")

add_executable(psg1
    ${PSG1_GENERATED_SRC}
    ${PS2RECOMP_DIR}/ps2xRuntime/src/main.cpp
    src/game_override.cpp
    src/unbuffered_stdio.cpp
)
set_source_files_properties(src/game_override.cpp src/unbuffered_stdio.cpp PROPERTIES SKIP_UNITY_BUILD_INCLUSION TRUE)

# Generated headers must win over the empty ones shipped in ps2xRuntime/include
target_include_directories(psg1 BEFORE PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/generated")
target_link_libraries(psg1 PRIVATE ps2_runtime)
ps2x_stage_ffmpeg_runtime_dlls(psg1)

set_target_properties(psg1 PROPERTIES
    UNITY_BUILD ON
    UNITY_BUILD_BATCH_SIZE 64
)
