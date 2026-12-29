// SPDX-License-Identifier: Apache-2.0

#include "settingspage.h"
#include "command.h"

#include <QDBusConnection>
#include <QDBusMessage>
#include <QDBusPendingCallWatcher>
#include <QDBusPendingReply>
#include <QProcess>
#include <QQmlEngine>

SettingsPage::SettingsPage(QObject *parent, const KPluginMetaData &data)
    : KQuickConfigModule(parent, data)
{
    // Changes apply at once; there is nothing for Apply, Reset or Defaults
    // to do.
    setButtons(NoAdditionalButton);
    qmlRegisterType<Command>("org.medleyos.settings", 1, 0, "Command");
}

void SettingsPage::restart()
{
    // The same call as Plasma's own "Restart" without confirmation. The user
    // has already confirmed in the page.
    const QDBusMessage message = QDBusMessage::createMethodCall(QStringLiteral("org.kde.Shutdown"),
                                                                QStringLiteral("/Shutdown"),
                                                                QStringLiteral("org.kde.Shutdown"),
                                                                QStringLiteral("logoutAndReboot"));
    auto *watcher = new QDBusPendingCallWatcher(QDBusConnection::sessionBus().asyncCall(message), this);
    connect(watcher, &QDBusPendingCallWatcher::finished, this, [](QDBusPendingCallWatcher *call) {
        call->deleteLater();
        const QDBusPendingReply<> reply = *call;
        // Outside a Plasma session, fall back to systemd.
        if (reply.isError()) {
            QProcess::startDetached(QStringLiteral("systemctl"), {QStringLiteral("reboot")});
        }
    });
}

void SettingsPage::launch(const QString &program, const QStringList &arguments)
{
    QProcess::startDetached(program, arguments);
}
