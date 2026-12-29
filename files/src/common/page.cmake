# medleyos_settings_page(NAME) builds a page of System Settings that only has
# QML (ui/main.qml), metadata (NAME.json) and translations (po/). The C++ part
# is the same for all: settingspage.cpp and command.cpp.
find_package(ECM 6.0 REQUIRED NO_MODULE)
set(CMAKE_MODULE_PATH ${ECM_MODULE_PATH})

include(KDEInstallDirs)
include(KDECMakeSettings)
include(KDECompilerSettings NO_POLICY_SCOPE)

find_package(Qt6 6.6 REQUIRED COMPONENTS Core DBus Qml Quick)
find_package(KF6 6.0 REQUIRED COMPONENTS CoreAddons I18n KCMUtils)

set(MEDLEYOS_COMMON ${CMAKE_CURRENT_LIST_DIR})

function(medleyos_settings_page name)
    configure_file(${MEDLEYOS_COMMON}/page.cpp.in page.cpp @ONLY)
    kcmutils_add_qml_kcm(${name} SOURCES
        ${CMAKE_CURRENT_BINARY_DIR}/page.cpp
        ${MEDLEYOS_COMMON}/settingspage.cpp ${MEDLEYOS_COMMON}/settingspage.h
        ${MEDLEYOS_COMMON}/command.cpp ${MEDLEYOS_COMMON}/command.h)
    target_compile_definitions(${name} PRIVATE TRANSLATION_DOMAIN="${name}")
    target_include_directories(${name} PRIVATE ${CMAKE_CURRENT_SOURCE_DIR} ${MEDLEYOS_COMMON})
    target_link_libraries(${name} PRIVATE
        Qt6::Core Qt6::DBus Qt6::Qml Qt6::Quick
        KF6::CoreAddons KF6::I18n KF6::KCMUtilsQuick)
    ki18n_install(po)
endfunction()
