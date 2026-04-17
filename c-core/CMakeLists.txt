cmake_minimum_required(VERSION 3.16)
project(hwdiscover_c VERSION 0.3.0 LANGUAGES C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)

find_package(SQLite3 REQUIRED)

set(HWDISCOVER_CORE_SOURCES
    src/main.c
    src/collectors.c
    src/database.c
    src/snapshot.c
    src/policies.c
    src/api_server.c
)

add_executable(hwdiscover-c ${HWDISCOVER_CORE_SOURCES})
target_include_directories(hwdiscover-c PRIVATE include)
target_link_libraries(hwdiscover-c PRIVATE SQLite::SQLite3)

set(HWDISCOVER_ALIAS_NAMES
    hwdiscover
    hwdiscover-config
    hwdiscover-bootconfig
    hwdiscover-secureboot
    hwdiscover-cpuopt
    hwdiscover-inputcontrol
    hwdiscover-memoryopt
    hwdiscover-appcompat
    hwdiscover-unifiedresource
    hwdiscover-universallauncher
    hwdiscover-security
    hwdiscover-ai
    hwdiscover-networkstack
    hwdiscover-timecontrol
)

foreach(alias_name IN LISTS HWDISCOVER_ALIAS_NAMES)
    add_executable(${alias_name} ${HWDISCOVER_CORE_SOURCES})
    target_include_directories(${alias_name} PRIVATE include)
    target_link_libraries(${alias_name} PRIVATE SQLite::SQLite3)
endforeach()

if(MSVC)
    target_compile_options(hwdiscover-c PRIVATE /W4)
    foreach(alias_name IN LISTS HWDISCOVER_ALIAS_NAMES)
        target_compile_options(${alias_name} PRIVATE /W4)
    endforeach()
else()
    target_compile_options(hwdiscover-c PRIVATE -Wall -Wextra -Wpedantic)
    foreach(alias_name IN LISTS HWDISCOVER_ALIAS_NAMES)
        target_compile_options(${alias_name} PRIVATE -Wall -Wextra -Wpedantic)
    endforeach()
endif()

install(TARGETS hwdiscover-c RUNTIME DESTINATION bin)
foreach(alias_name IN LISTS HWDISCOVER_ALIAS_NAMES)
    install(TARGETS ${alias_name} RUNTIME DESTINATION bin)
endforeach()

if(WIN32)
    target_link_libraries(hwdiscover-c PRIVATE ws2_32)
    foreach(alias_name IN LISTS HWDISCOVER_ALIAS_NAMES)
        target_link_libraries(${alias_name} PRIVATE ws2_32)
    endforeach()
endif()


