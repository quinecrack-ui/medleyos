# System Settings module that turns Easy Anti-Cheat support on and off.
# It is a front end for /usr/bin/medleyos-anticheat: it reads
# `medleyos-anticheat status --machine` and runs
# `pkexec medleyos-anticheat enable|disable --yes`.
#
# Built in the kcm-build stage of the image (recipes/common/stages.yml,
# files/scripts/build-kcm-anticheat.sh) against the same Qt and KDE Frameworks
# as the final image.
cmake_minimum_required(VERSION 3.22)
project(kcm_medleyos_anticheat LANGUAGES CXX)

find_package(ECM 6.0 REQUIRED NO_MODULE)
set(CMAKE_MODULE_PATH ${ECM_MODULE_PATH})

include(KDEInstallDirs)
include(KDECMakeSettings)
include(KDECompilerSettings NO_POLICY_SCOPE)

find_package(Qt6 6.6 REQUIRED COMPONENTS Core DBus Qml Quick)
find_package(KF6 6.0 REQUIRED COMPONENTS CoreAddons I18n KCMUtils)

add_definitions(-DTRANSLATION_DOMAIN=\"kcm_medleyos_anticheat\")

kcmutils_add_qml_kcm(kcm_medleyos_anticheat SOURCES anticheatmodule.cpp anticheatmodule.h)
target_link_libraries(kcm_medleyos_anticheat PRIVATE
    Qt6::Core
    Qt6::DBus
    Qt6::Qml
    Qt6::Quick
    KF6::CoreAddons
    KF6::I18n
    KF6::KCMUtilsQuick
)

ki18n_install(po)
