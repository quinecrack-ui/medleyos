# "Summary" page of System Settings. It runs the medleyos-* commands of the other
# pages.
# See ../common/page.cmake.
cmake_minimum_required(VERSION 3.22)
project(kcm_medleyos_summary LANGUAGES CXX)

include(../common/page.cmake)
medleyos_settings_page(kcm_medleyos_summary)
