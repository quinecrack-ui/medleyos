// SPDX-License-Identifier: Apache-2.0

#include "updatesmodule.h"

#include <KLocalizedString>
#include <KPluginFactory>

#include <QDBusConnection>
#include <QDBusMessage>
#include <QDBusPendingCallWatcher>
#include <QDBusPendingReply>
#include <QDate>
#include <QDateTime>
#include <QLocale>
#include <QProcess>

K_PLUGIN_CLASS_WITH_JSON(UpdatesModule, "kcm_medleyos_updates.json")

namespace
{
const QString s_command = QStringLiteral("/usr/bin/medleyos-update");
const QString s_checking = QStringLiteral("checking");
const QString s_installing = QStringLiteral("installing");
const QString s_switching = QStringLiteral("switching");

// pkexec exit codes when the password prompt is dismissed or refused.
constexpr int s_pkexecDismissed = 126;
constexpr int s_pkexecNotAuthorized = 127;

// Last non-empty line of the command's output, which is where
// medleyos-update explains why it stopped. Its messages are in the
// translation catalog too; one that is not there is shown in English.
QString explanation(const QByteArray &output)
{
    const QStringList lines = QString::fromUtf8(output).split(QLatin1Char('\n'), Qt::SkipEmptyParts);
    if (lines.isEmpty()) {
        return i18n("medleyos-update stopped without an explanation.");
    }
    return i18n(lines.last().trimmed().toUtf8().constData());
}

// "NAME|TIME|FLAGS|NUMBER" from a version= line, as the page uses it. There can be
// several versions built on the same day, so the date includes the time.
QVariantMap parseVersion(const QString &text)
{
    const QStringList fields = text.trimmed().split(QLatin1Char('|'));
    const QStringList flags = fields.value(2).split(QLatin1Char(','));
    const qint64 seconds = fields.value(1).toLongLong();
    QString date;
    if (seconds > 0) {
        const QDateTime built = QDateTime::fromSecsSinceEpoch(seconds);
        const QLocale locale;
        date = locale.toString(built.date(), QLocale::LongFormat) + QStringLiteral(", ")
            + locale.toString(built.time(), QLocale::ShortFormat);
    }
    return {
        {QStringLiteral("name"), fields.value(0)},
        {QStringLiteral("date"), date},
        {QStringLiteral("number"), fields.value(3)},
        {QStringLiteral("booted"), flags.contains(QLatin1String("booted"))},
        {QStringLiteral("next"), flags.contains(QLatin1String("next"))},
        {QStringLiteral("download"), flags.contains(QLatin1String("download"))},
    };
}
}

UpdatesModule::UpdatesModule(QObject *parent, const KPluginMetaData &data)
    : KQuickConfigModule(parent, data)
{
    // Nothing here waits for Apply, Reset or Defaults.
    setButtons(NoAdditionalButton);
    m_pollTimer.setSingleShot(true);
    m_pollTimer.setInterval(5000);
    connect(&m_pollTimer, &QTimer::timeout, this, [this] {
        readState(QStringLiteral("status"));
    });
    // Opening the page does not use the network; that is what the button is
    // for.
    readState(QStringLiteral("status"));
}

UpdatesModule::~UpdatesModule()
{
    // Changing page destroys this object. A command started with pkexec runs
    // as root and cannot be stopped from here, and QProcess would wait for it
    // up to 30 seconds with the window frozen. Let go of it: the task goes
    // on, and the page reads the state again when it is opened.
    const auto processes = findChildren<QProcess *>(Qt::FindDirectChildrenOnly);
    for (QProcess *process : processes) {
        process->disconnect(this);
        process->setParent(nullptr);
        connect(process, &QProcess::finished, process, &QObject::deleteLater);
    }
}

QString UpdatesModule::state() const
{
    return m_state;
}

QString UpdatesModule::date() const
{
    return m_date;
}

QString UpdatesModule::number() const
{
    return m_number;
}

bool UpdatesModule::kept() const
{
    return m_kept;
}

QVariantList UpdatesModule::versions() const
{
    return m_versions;
}

QString UpdatesModule::task() const
{
    return m_task;
}

QString UpdatesModule::errorText() const
{
    return m_errorText;
}

void UpdatesModule::setTask(const QString &task)
{
    if (m_task != task) {
        m_task = task;
        Q_EMIT taskChanged();
    }
}

void UpdatesModule::setErrorText(const QString &text)
{
    if (m_errorText != text) {
        m_errorText = text;
        Q_EMIT errorTextChanged();
    }
}

void UpdatesModule::setState(const QString &state, const QString &date, bool kept, const QString &number)
{
    if (m_state != state || m_date != date || m_kept != kept || m_number != number) {
        m_state = state;
        m_date = date;
        m_kept = kept;
        m_number = number;
        Q_EMIT stateChanged();
    }
}

void UpdatesModule::readState(const QString &action, bool announce)
{
    const bool checking = action == QLatin1String("check");
    auto *process = new QProcess(this);
    process->setProcessChannelMode(QProcess::MergedChannels);
    connect(process, &QProcess::finished, this, [this, process, checking, announce](int exitCode, QProcess::ExitStatus exitStatus) {
        process->deleteLater();
        const QByteArray output = process->readAll();
        const bool wasInstalling = m_state == s_installing;
        setTask(QString());
        if (exitStatus != QProcess::NormalExit || exitCode != 0) {
            setErrorText(explanation(output));
            return;
        }
        QString state;
        QString date;
        QString number;
        bool kept = false;
        QVariantList versions;
        const QStringList lines = QString::fromUtf8(output).split(QLatin1Char('\n'), Qt::SkipEmptyParts);
        for (const QString &line : lines) {
            if (line.startsWith(QLatin1String("state="))) {
                state = line.mid(6).trimmed();
            } else if (line.startsWith(QLatin1String("date="))) {
                const QDate parsed = QDate::fromString(line.mid(5).trimmed(), Qt::ISODate);
                date = parsed.isValid() ? QLocale().toString(parsed, QLocale::LongFormat) : QString();
            } else if (line.startsWith(QLatin1String("number="))) {
                number = line.mid(7).trimmed();
            } else if (line.startsWith(QLatin1String("kept="))) {
                kept = line.mid(5).trimmed() == QLatin1String("yes");
            } else if (line.startsWith(QLatin1String("version="))) {
                versions.append(parseVersion(line.mid(8)));
            }
        }
        if (m_versions != versions) {
            m_versions = versions;
            Q_EMIT versionsChanged();
        }
        const bool waitsForRestart = state == QLatin1String("ready") || state == QLatin1String("switched");
        setState(state, date, kept, number);
        if (wasInstalling && state != s_installing && !waitsForRestart) {
            // It was started before opening the page, so nobody else says it.
            setErrorText(i18n("The update did not finish. The system has not changed. Look for updates to try again."));
        }
        if (state == s_installing) {
            setTask(s_installing);
            m_pollTimer.start();
        } else if (state == QLatin1String("available") && checking) {
            Q_EMIT updateFound();
        } else if (waitsForRestart && (checking || wasInstalling || announce)) {
            Q_EMIT restartNeeded();
        }
    });
    connect(process, &QProcess::errorOccurred, this, [this, process](QProcess::ProcessError error) {
        if (error == QProcess::FailedToStart) {
            process->deleteLater();
            setTask(QString());
            setErrorText(i18n("Could not run %1.", s_command));
        }
    });
    process->start(s_command, {action, QStringLiteral("--machine")});
}

void UpdatesModule::check()
{
    if (!m_task.isEmpty()) {
        return;
    }
    setErrorText(QString());
    setTask(s_checking);
    readState(QStringLiteral("check"));
}

void UpdatesModule::install()
{
    runAsRoot(s_installing, {QStringLiteral("install")});
}

void UpdatesModule::rollback(const QString &name)
{
    runAsRoot(s_switching, {QStringLiteral("rollback"), name});
}

void UpdatesModule::runAsRoot(const QString &task, const QStringList &arguments)
{
    if (!m_task.isEmpty()) {
        return;
    }
    setErrorText(QString());
    setTask(task);
    auto *process = new QProcess(this);
    process->setProcessChannelMode(QProcess::MergedChannels);
    connect(process, &QProcess::finished, this, [this, process](int exitCode, QProcess::ExitStatus exitStatus) {
        process->deleteLater();
        const QByteArray output = process->readAll();
        if (exitStatus == QProcess::NormalExit && exitCode == 0) {
            // The task ends when the new state is known.
            readState(QStringLiteral("status"), true);
            return;
        }
        setTask(QString());
        if (exitStatus != QProcess::NormalExit || (exitCode != s_pkexecDismissed && exitCode != s_pkexecNotAuthorized)) {
            setErrorText(explanation(output));
        }
    });
    connect(process, &QProcess::errorOccurred, this, [this, process](QProcess::ProcessError error) {
        if (error == QProcess::FailedToStart) {
            process->deleteLater();
            setTask(QString());
            setErrorText(i18n("Could not ask for the password: pkexec is missing."));
        }
    });
    process->start(QStringLiteral("pkexec"), QStringList{s_command} + arguments);
}

void UpdatesModule::restartNow()
{
    // The same call Plasma's own "Restart" makes when it does not ask for
    // confirmation (org.kde.Shutdown, from plasma-workspace). The user has
    // already confirmed in the page's dialog.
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

#include "updatesmodule.moc"
