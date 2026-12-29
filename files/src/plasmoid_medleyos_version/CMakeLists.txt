# Panel icon that appears while the computer runs an older version of MedleyOS
# and a newer one is on the disk. It is only QML: this project installs it and
# compiles its translations. /usr/libexec/medleyos-version-icon decides when
# the icon is in the panel.
#
# Built in the kcms stage of the image (recipes/common/stages.yml,
# files/scripts/build-kcms.sh).
cmake_minimum_required(VERSION 3.22)
project(plasmoid_medleyos_version LANGUAGES CXX)

find_package(ECM 6.0 REQUIRED NO_MODULE)
set(CMAKE_MODULE_PATH ${ECM_MODULE_PATH})

include(KDEInstallDirs)

find_package(Qt6 6.6 REQUIRED COMPONENTS Core)
find_package(KF6 6.0 REQUIRED COMPONENTS I18n)

install(DIRECTORY package/ DESTINATION ${KDE_INSTALL_DATADIR}/plasma/plasmoids/org.medleyos.version)
ki18n_install(po)
