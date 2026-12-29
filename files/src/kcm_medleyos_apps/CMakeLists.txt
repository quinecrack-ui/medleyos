# "Installed Apps" page of System Settings. What it shows comes from `medleyos-open list --machine`.
# See ../common/page.cmake.
cmake_minimum_required(VERSION 3.22)
project(kcm_medleyos_apps LANGUAGES CXX)

include(../common/page.cmake)
medleyos_settings_page(kcm_medleyos_apps)
