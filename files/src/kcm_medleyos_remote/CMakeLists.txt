# "Remote Access" page of System Settings. It runs `medleyos-remote`.
# See ../common/page.cmake.
cmake_minimum_required(VERSION 3.22)
project(kcm_medleyos_remote LANGUAGES CXX)

include(../common/page.cmake)
medleyos_settings_page(kcm_medleyos_remote)
