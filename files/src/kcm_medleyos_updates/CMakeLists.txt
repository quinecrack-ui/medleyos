# System Settings page that looks for MedleyOS updates, installs them when the
# user asks and goes back to a version installed before. It is a front end for /usr/bin/medleyos-update: it reads
# `medleyos-update check|status --machine` and runs
# `pkexec medleyos-update install|rollback`.
#
# Built in the kcms stage of the image (recipes/common/stages.yml,
# files/scripts/build-kcms.sh) against the same Qt and KDE Frameworks as the
# final image.
cmake_minimum_required(VERSION 3.22)
project(kcm_medleyos_updates LANGUAGES CXX)

find_package(ECM 6.0 REQUIRED NO_MODULE)
set(CMAKE_MODULE_PATH ${ECM_MODULE_PATH})

include(KDEInstallDirs)
include(KDECMakeSettings)
include(KDECompilerSettings NO_POLICY_SCOPE)

find_package(Qt6 6.6 REQUIRED COMPONENTS Core DBus Qml Quick)
find_package(KF6 6.0 REQUIRED COMPONENTS CoreAddons I18n KCMUtils)

add_definitions(-DTRANSLATION_DOMAIN=\"kcm_medleyos_updates\")

kcmutils_add_qml_kcm(kcm_medleyos_updates SOURCES updatesmodule.cpp updatesmodule.h)
target_link_libraries(kcm_medleyos_updates PRIVATE
    Qt6::Core
    Qt6::DBus
    Qt6::Qml
    Qt6::Quick
    KF6::CoreAddons
    KF6::I18n
    KF6::KCMUtilsQuick
)

ki18n_install(po)
