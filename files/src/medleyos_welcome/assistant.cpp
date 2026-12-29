// SPDX-License-Identifier: Apache-2.0

#include "assistant.h"
#include "command.h"

#include <QDBusConnection>
#include <QDBusMessage>
#include <QDBusPendingCallWatcher>
#include <QDBusPendingReply>
#include <QFile>
#include <QProcess>
#include <QSettings>

namespace
{
const QString s_opened = QStringLiteral("opened");
// Boot in which anti-cheat support was turned on. The check only makes sense
// in a later one.
const QString s_antiCheatBoot = QStringLiteral("antiCheatBoot");

Assistant *s_instance = nullptr;
bool s_resumeAntiCheat = false;
int s_busy = 0;

// ~/.config/medleyos/assistant.conf
QSettings settings()
{
    return QSettings(QStringLiteral("medleyos"), QStringLiteral("assistant"));
}

QString bootId()
{
    QFile file(QStringLiteral("/proc/sys/kernel/random/boot_id"));
    return file.open(QIODevice::ReadOnly) ? QString::fromLatin1(file.readAll()).trimmed() : QString();
}
}

Assistant::Assistant(QObject *parent)
    : QObject(parent)
{
    s_instance = this;
    Command::onBusy = &Assistant::addBusy;
}

Assistant::~Assistant()
{
    s_instance = nullptr;
}

bool Assistant::shouldOpen(bool autostart)
{
    QSettings config = settings();
    const QString turnedOnIn = config.value(s_antiCheatBoot).toString();
    s_resumeAntiCheat = !turnedOnIn.isEmpty() && turnedOnIn != bootId();
    if (autostart && config.value(s_opened).toBool() && !s_resumeAntiCheat) {
        return false;
    }
    // Written when it opens, not when it is finished: closing it is also an
    // answer, and it must not come back at every login.
    config.setValue(s_opened, true);
    if (s_resumeAntiCheat) {
        config.remove(s_antiCheatBoot);
    }
    config.sync();
    return true;
}

void Assistant::addBusy(int change)
{
    s_busy += change;
    if (s_instance) {
        Q_EMIT s_instance->busyChanged();
    }
}

bool Assistant::resumeAntiCheat() const
{
    return s_resumeAntiCheat;
}

int Assistant::busy() const
{
    return s_busy;
}

void Assistant::rememberAntiCheat()
{
    settings().setValue(s_antiCheatBoot, bootId());
}

void Assistant::restart()
{
    // The same call as Plasma's own "Restart" without confirmation. The user
    // has already confirmed in the assistant.
    const QDBusMessage message = QDBusMessage::createMethodCall(QStringLiteral("org.kde.Shutdown"),
                                                                QStringLiteral("/Shutdown"),
                                                                QStringLiteral("org.kde.Shutdown"),
                                                                QStringLiteral("logoutAndReboot"));
    auto *watcher = new QDBusPendingCallWatcher(QDBusConnection::sessionBus().asyncCall(message), this);
    connect(watcher, &QDBusPendingCallWatcher::finished, this, [this](QDBusPendingCallWatcher *call) {
        call->deleteLater();
        const QDBusPendingReply<> reply = *call;
        // Outside a Plasma session, fall back to systemd.
        if (reply.isError() && !QProcess::startDetached(QStringLiteral("systemctl"), {QStringLiteral("reboot")})) {
            Q_EMIT restartFailed();
        }
    });
}

void Assistant::launch(const QString &program, const QStringList &arguments)
{
    QProcess::startDetached(program, arguments);
}
