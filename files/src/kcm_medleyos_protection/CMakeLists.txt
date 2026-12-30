# "Protection" page of System Settings. It runs `medleyos-protection`.
# See ../common/page.cmake.
cmake_minimum_required(VERSION 3.22)
project(kcm_medleyos_protection LANGUAGES CXX)

include(../common/page.cmake)
medleyos_settings_page(kcm_medleyos_protection)
