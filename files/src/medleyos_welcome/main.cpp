// SPDX-License-Identifier: Apache-2.0
//
// First-boot assistant of MedleyOS. Usage:
//   medleyos-welcome               open it (application menu)
//   medleyos-welcome --autostart   open it only if this user has never seen it,
//                                  or to check the anti-cheat requirements after
//                                  the restart that turned them on (login)

#include "assistant.h"

#include <KAboutData>
#include <KDBusService>
#include <KIconTheme>
#include <KLocalizedQmlContext>
#include <KLocalizedString>

#include <QApplication>
#include <QCommandLineParser>
#include <QIcon>
#include <QQmlApplicationEngine>
#include <QQuickStyle>
#include <QQuickWindow>

int main(int argc, char *argv[])
{
    KIconTheme::initTheme();
    // QApplication and not QGuiApplication: the desktop style of KDE draws the
    // controls with Qt Widgets.
    QApplication app(argc, argv);
    KLocalizedString::setApplicationDomain("medleyos-welcome");
    if (qEnvironmentVariableIsEmpty("QT_QUICK_CONTROLS_STYLE")) {
        QQuickStyle::setStyle(QStringLiteral("org.kde.desktop"));
    }

    KAboutData about(QStringLiteral("welcome"), i18n("MedleyOS Assistant"), QStringLiteral("1.0"));
    about.setOrganizationDomain("medleyos.org");
    about.setDesktopFileName(QStringLiteral("org.medleyos.welcome"));
    KAboutData::setApplicationData(about);
    QApplication::setWindowIcon(QIcon::fromTheme(QStringLiteral("medleyos-logo")));

    QCommandLineParser parser;
    const QCommandLineOption autostart(QStringLiteral("autostart"), i18n("Open only if there is something to show at login."));
    parser.addOption(autostart);
    parser.addHelpOption();
    parser.process(app);

    if (!Assistant::shouldOpen(parser.isSet(autostart))) {
        return 0;
    }

    // Opening it again from the menu brings the open window to the front.
    KDBusService service(KDBusService::Unique);

    QQmlApplicationEngine engine;
    KLocalization::setupLocalizedContext(&engine);
    QObject::connect(
        &engine,
        &QQmlApplicationEngine::objectCreationFailed,
        &app,
        [] {
            QCoreApplication::exit(1);
        },
        Qt::QueuedConnection);
    engine.loadFromModule("org.medleyos.welcome", "Main");

    QObject::connect(&service, &KDBusService::activateRequested, &engine, [&engine] {
        if (auto *window = qobject_cast<QQuickWindow *>(engine.rootObjects().value(0))) {
            window->show();
            window->raise();
            window->requestActivate();
        }
    });
    return app.exec();
}
