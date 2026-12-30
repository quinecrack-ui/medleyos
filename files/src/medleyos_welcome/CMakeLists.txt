# First-boot assistant. It opens the first time each user logs in and lets
# them set up what MedleyOS ships without configuring. It is a front end: the
# work is done by the medleyos-* commands in /usr/bin.
#
# Built in the kcms stage of the image (recipes/common/stages.yml,
# files/scripts/build-kcms.sh) against the same Qt and KDE Frameworks as the
# final image.
cmake_minimum_required(VERSION 3.22)
project(medleyos_welcome LANGUAGES CXX)

find_package(ECM 6.0 REQUIRED NO_MODULE)
set(CMAKE_MODULE_PATH ${ECM_MODULE_PATH})

include(KDEInstallDirs)
include(KDECMakeSettings)
include(KDECompilerSettings NO_POLICY_SCOPE)

find_package(Qt6 6.6 REQUIRED COMPONENTS Core DBus Gui Qml Quick QuickControls2 Widgets)
find_package(KF6 6.8 REQUIRED COMPONENTS CoreAddons DBusAddons I18n IconThemes)

qt_policy(SET QTP0001 NEW)

add_executable(medleyos-welcome main.cpp assistant.cpp assistant.h
    ../common/command.cpp ../common/command.h)
# The generated registration of the QML types includes command.h by its name.
target_include_directories(medleyos-welcome PRIVATE ../common)

qt_add_qml_module(medleyos-welcome
    URI org.medleyos.welcome
    VERSION 1.0
    QML_FILES
        ui/Main.qml
        ui/Step.qml
        ui/Paragraph.qml
        ui/CheckRow.qml
        ui/DesktopChoice.qml
        ui/WelcomeStep.qml
        ui/AppearanceStep.qml
        ui/AndroidStep.qml
        ui/WindowsAppsStep.qml
        ui/ProtectionStep.qml
        ui/AntiCheatStep.qml
        ui/GamesStep.qml
        ui/FinishStep.qml
)
target_link_libraries(medleyos-welcome PRIVATE
    Qt6::Core
    Qt6::DBus
    Qt6::Gui
    Qt6::Qml
    Qt6::Quick
    Qt6::QuickControls2
    Qt6::Widgets
    KF6::CoreAddons
    KF6::DBusAddons
    KF6::I18n
    KF6::I18nQml
    KF6::IconThemes
)

install(TARGETS medleyos-welcome ${KDE_INSTALL_TARGETS_DEFAULT_ARGS})
install(FILES org.medleyos.welcome.desktop DESTINATION ${KDE_INSTALL_APPDIR})
# Runs at every login and closes at once unless there is something to show.
install(FILES org.medleyos.welcome-autostart.desktop DESTINATION /etc/xdg/autostart)

ki18n_install(po)
