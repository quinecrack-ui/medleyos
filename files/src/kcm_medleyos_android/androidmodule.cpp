// SPDX-License-Identifier: Apache-2.0

#include "androidmodule.h"

#include <KLocalizedString>
#include <KPluginFactory>

#include <QProcess>

K_PLUGIN_CLASS_WITH_JSON(AndroidModule, "kcm_medleyos_android.json")

namespace
{
const QString s_command = QStringLiteral("/usr/bin/medleyos-android");

// pkexec exit codes when the password prompt is dismissed or refused.
constexpr int s_pkexecDismissed = 126;
constexpr int s_pkexecNotAuthorized = 127;

// Last non-empty line of the command's output, which is where
// medleyos-android explains why it stopped. Its messages are in the
// translation catalog too; one that is not there is shown in English.
QString explanation(const QByteArray &output)
{
    const QStringList lines = QString::fromUtf8(output).split(QLatin1Char('\n'), Qt::SkipEmptyParts);
    if (lines.isEmpty()) {
        return i18n("medleyos-android stopped without an explanation.");
    }
    return i18n(lines.last().trimmed().toUtf8().constData());
}
}

AndroidModule::AndroidModule(QObject *parent, const KPluginMetaData &data)
    : KQuickConfigModule(parent, data)
{
    // Changes apply at once; there is nothing for Apply, Reset or Defaults
    // to do.
    setButtons(NoAdditionalButton);
    refresh();
}

bool AndroidModule::loaded() const
{
    return m_loaded;
}

bool AndroidModule::ready() const
{
    return m_ready;
}

bool AndroidModule::armOn() const
{
    return m_armOn;
}

bool AndroidModule::busy() const
{
    return m_busy;
}

bool AndroidModule::changing() const
{
    return m_changing;
}

QString AndroidModule::errorText() const
{
    return m_errorText;
}

void AndroidModule::setBusy(bool busy, bool changing)
{
    if (m_busy != busy || m_changing != changing) {
        m_busy = busy;
        m_changing = changing;
        Q_EMIT busyChanged();
    }
}

void AndroidModule::setErrorText(const QString &text)
{
    if (m_errorText != text) {
        m_errorText = text;
        Q_EMIT errorTextChanged();
    }
}

void AndroidModule::refresh()
{
    if (m_changing) {
        return;
    }
    setBusy(true);
    auto *process = new QProcess(this);
    process->setProcessChannelMode(QProcess::MergedChannels);
    connect(process, &QProcess::finished, this, [this, process](int exitCode, QProcess::ExitStatus exitStatus) {
        process->deleteLater();
        const QByteArray output = process->readAll();
        if (exitStatus != QProcess::NormalExit || exitCode != 0) {
            setErrorText(explanation(output));
        } else {
            const QList<QByteArray> lines = output.split('\n');
            m_loaded = true;
            m_ready = lines.contains("android=yes");
            m_armOn = lines.contains("arm=yes");
            Q_EMIT stateChanged();
        }
        setBusy(false);
        Q_EMIT stateRefreshed();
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

void AndroidModule::setArm(bool on)
{
    if (m_busy) {
        return;
    }
    setErrorText(QString());
    setBusy(true, true);
    // Without a parent: closing System Settings must not stop the change
    // halfway.
    auto *process = new QProcess;
    process->setProcessChannelMode(QProcess::MergedChannels);
    connect(process, &QProcess::finished, process, &QObject::deleteLater);
    connect(process, &QProcess::finished, this, [this, process](int exitCode, QProcess::ExitStatus exitStatus) {
        const QByteArray output = process->readAll();
        if (exitStatus != QProcess::NormalExit
            || (exitCode != 0 && exitCode != s_pkexecDismissed && exitCode != s_pkexecNotAuthorized)) {
            setErrorText(explanation(output));
        }
        // Read the state again in every case, so that the switch shows what
        // the system really has.
        setBusy(false);
        refresh();
    });
    connect(process, &QProcess::errorOccurred, this, [this, process](QProcess::ProcessError error) {
        if (error == QProcess::FailedToStart) {
            process->deleteLater();
            setErrorText(i18n("Could not ask for the password: pkexec is missing."));
            setBusy(false);
            refresh();
        }
    });
    process->start(QStringLiteral("pkexec"), {s_command, QStringLiteral("arm"), on ? QStringLiteral("on") : QStringLiteral("off")});
}

void AndroidModule::openAssistant()
{
    if (!QProcess::startDetached(QStringLiteral("medleyos-welcome"), {})) {
        setErrorText(i18n("Could not run %1.", QStringLiteral("medleyos-welcome")));
    }
}

#include "androidmodule.moc"
