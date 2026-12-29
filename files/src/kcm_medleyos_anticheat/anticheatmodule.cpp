// SPDX-License-Identifier: Apache-2.0

#include "anticheatmodule.h"

#include <KLocalizedString>
#include <KPluginFactory>

#include <QDBusConnection>
#include <QDBusMessage>
#include <QDBusPendingCallWatcher>
#include <QDBusPendingReply>
#include <QProcess>

K_PLUGIN_CLASS_WITH_JSON(AntiCheatModule, "kcm_medleyos_anticheat.json")

namespace
{
const QString s_command = QStringLiteral("/usr/bin/medleyos-anticheat");

// pkexec exit codes when the password prompt is dismissed or refused.
constexpr int s_pkexecDismissed = 126;
constexpr int s_pkexecNotAuthorized = 127;

// Last non-empty line of the command's output, which is where
// medleyos-anticheat explains why it stopped.
QString lastLine(const QByteArray &output)
{
    const QStringList lines = QString::fromUtf8(output).split(QLatin1Char('\n'), Qt::SkipEmptyParts);
    return lines.isEmpty() ? QString() : lines.last().trimmed();
}
}

AntiCheatModule::AntiCheatModule(QObject *parent, const KPluginMetaData &data)
    : KQuickConfigModule(parent, data)
{
    // Changes apply at once; there is nothing for Apply, Reset or Defaults
    // to do.
    setButtons(NoAdditionalButton);
    refresh();
}

AntiCheatModule::~AntiCheatModule()
{
    // Changing page destroys this object. A command started with pkexec runs
    // as root and cannot be stopped from here, and QProcess would wait for it
    // up to 30 seconds with the window frozen. Let go of it: the change goes
    // on, and the page reads the state again when it is opened.
    const auto processes = findChildren<QProcess *>(Qt::FindDirectChildrenOnly);
    for (QProcess *process : processes) {
        process->disconnect(this);
        process->setParent(nullptr);
        connect(process, &QProcess::finished, process, &QObject::deleteLater);
    }
}

QString AntiCheatModule::nowState() const
{
    return m_nowState;
}

QString AntiCheatModule::nextState() const
{
    return m_nextState;
}

QString AntiCheatModule::blocker() const
{
    return m_blocker;
}

bool AntiCheatModule::busy() const
{
    return m_busy;
}

QString AntiCheatModule::errorText() const
{
    return m_errorText;
}

void AntiCheatModule::setBusy(bool busy)
{
    if (m_busy != busy) {
        m_busy = busy;
        Q_EMIT busyChanged();
    }
}

void AntiCheatModule::setErrorText(const QString &text)
{
    if (m_errorText != text) {
        m_errorText = text;
        Q_EMIT errorTextChanged();
    }
}

void AntiCheatModule::refresh()
{
    readStatus(false);
}

void AntiCheatModule::readStatus(bool afterChange)
{
    setBusy(true);
    auto *process = new QProcess(this);
    process->setProcessChannelMode(QProcess::MergedChannels);
    connect(process, &QProcess::finished, this, [this, process, afterChange](int exitCode, QProcess::ExitStatus exitStatus) {
        process->deleteLater();
        const QByteArray output = process->readAll();
        if (exitStatus != QProcess::NormalExit || exitCode != 0) {
            setErrorText(i18n("Could not read the current settings: %1", lastLine(output)));
        } else {
            QString now;
            QString next;
            QString blocker;
            const QStringList lines = QString::fromUtf8(output).split(QLatin1Char('\n'), Qt::SkipEmptyParts);
            for (const QString &line : lines) {
                const qsizetype equals = line.indexOf(QLatin1Char('='));
                if (equals < 0) {
                    continue;
                }
                const QString key = line.left(equals);
                const QString value = line.mid(equals + 1).trimmed();
                if (key == QLatin1String("now")) {
                    now = value;
                } else if (key == QLatin1String("next")) {
                    next = value;
                } else if (key == QLatin1String("blocker")) {
                    blocker = value;
                }
            }
            if (now != m_nowState || next != m_nextState || blocker != m_blocker) {
                m_nowState = now;
                m_nextState = next;
                m_blocker = blocker;
                Q_EMIT stateChanged();
            }
        }
        setBusy(false);
        Q_EMIT stateRefreshed();
        if (afterChange && !m_nextState.isEmpty() && m_nowState != m_nextState) {
            Q_EMIT restartNeeded();
        }
    });
    connect(process, &QProcess::errorOccurred, this, [this, process](QProcess::ProcessError error) {
        if (error == QProcess::FailedToStart) {
            process->deleteLater();
            setErrorText(i18n("Could not run %1.", s_command));
            setBusy(false);
            Q_EMIT stateRefreshed();
        }
    });
    process->start(s_command, {QStringLiteral("status"), QStringLiteral("--machine")});
}

void AntiCheatModule::setSupport(bool enabled)
{
    if (m_busy) {
        return;
    }
    setErrorText(QString());
    setBusy(true);
    auto *process = new QProcess(this);
    process->setProcessChannelMode(QProcess::MergedChannels);
    connect(process, &QProcess::finished, this, [this, process](int exitCode, QProcess::ExitStatus exitStatus) {
        process->deleteLater();
        const QByteArray output = process->readAll();
        if (exitStatus != QProcess::NormalExit) {
            setErrorText(i18n("The change was interrupted. Nothing was changed."));
        } else if (exitCode != 0 && exitCode != s_pkexecDismissed && exitCode != s_pkexecNotAuthorized) {
            setErrorText(lastLine(output));
        }
        // Read the state again in every case, so that the switch shows what
        // the system really has.
        readStatus(exitStatus == QProcess::NormalExit && exitCode == 0);
    });
    connect(process, &QProcess::errorOccurred, this, [this, process](QProcess::ProcessError error) {
        if (error == QProcess::FailedToStart) {
            process->deleteLater();
            setErrorText(i18n("Could not ask for the password: pkexec is missing."));
            readStatus(false);
        }
    });
    process->start(QStringLiteral("pkexec"),
                   {s_command, enabled ? QStringLiteral("enable") : QStringLiteral("disable"), QStringLiteral("--yes")});
}

void AntiCheatModule::restartNow()
{
    // The same call Plasma's own "Restart" makes when it does not ask for
    // confirmation (org.kde.Shutdown, from plasma-workspace). The user has
    // already confirmed in the module's dialog.
    QDBusMessage message = QDBusMessage::createMethodCall(QStringLiteral("org.kde.Shutdown"),
                                                          QStringLiteral("/Shutdown"),
                                                          QStringLiteral("org.kde.Shutdown"),
                                                          QStringLiteral("logoutAndReboot"));
    auto *watcher = new QDBusPendingCallWatcher(QDBusConnection::sessionBus().asyncCall(message), this);
    connect(watcher, &QDBusPendingCallWatcher::finished, this, [this](QDBusPendingCallWatcher *call) {
        call->deleteLater();
        const QDBusPendingReply<> reply = *call;
        if (reply.isError()) {
            // Outside a Plasma session, fall back to systemd.
            if (!QProcess::startDetached(QStringLiteral("systemctl"), {QStringLiteral("reboot")})) {
                setErrorText(i18n("Could not restart the computer. Restart it from the application menu."));
            }
        }
    });
}

void AntiCheatModule::checkRequirements()
{
    QProcess::startDetached(QStringLiteral("konsole"), {QStringLiteral("--hold"), QStringLiteral("-e"), QStringLiteral("medleyos-check-anticheat")});
}

#include "anticheatmodule.moc"
