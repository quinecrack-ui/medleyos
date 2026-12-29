// SPDX-License-Identifier: Apache-2.0

#include "command.h"

#include <KLocalizedString>

#include <QRegularExpression>

namespace
{
// pkexec exit codes when the password prompt is dismissed or refused.
constexpr int s_pkexecDismissed = 126;
constexpr int s_pkexecNotAuthorized = 127;
}

Command::Command(QObject *parent)
    : QObject(parent)
{
}

Command::~Command()
{
    if (m_process) {
        // A command started with pkexec runs as root and cannot be stopped
        // from here, and QProcess would wait for it. Let go of it: it ends by
        // itself when it finds nobody reading its output.
        m_process->disconnect(this);
        m_process->setParent(nullptr);
        addBusy(-1);
    }
}

void Command::addBusy(int change)
{
    if (onBusy) {
        onBusy(change);
    }
}

bool Command::running() const
{
    return m_process != nullptr;
}

QVariantMap Command::values() const
{
    return m_values;
}

QString Command::errorText() const
{
    return m_errorText;
}

QStringList Command::all(const QString &key) const
{
    QStringList found;
    for (const auto &[name, value] : m_lines) {
        if (name == key) {
            found.append(value);
        }
    }
    return found;
}

void Command::setErrorText(const QString &text)
{
    if (m_errorText != text) {
        m_errorText = text;
        Q_EMIT errorTextChanged();
    }
}

void Command::readLines(bool atEnd)
{
    m_pending += m_process->readAll();
    bool changed = false;
    while (true) {
        qsizetype end = m_pending.indexOf('\n');
        if (end < 0) {
            if (!atEnd || m_pending.isEmpty()) {
                break;
            }
            end = m_pending.size();
        }
        const QString line = QString::fromUtf8(m_pending.first(end)).trimmed();
        m_pending.remove(0, end + 1);
        static const QRegularExpression s_pair(QStringLiteral("^([a-z]+)=(.*)$"));
        const QRegularExpressionMatch match = s_pair.match(line);
        if (match.hasMatch()) {
            m_lines.append({match.captured(1), match.captured(2)});
            m_values.insert(match.captured(1), match.captured(2));
            changed = true;
        } else if (!line.isEmpty()) {
            m_lastMessage = line;
        }
    }
    if (changed) {
        Q_EMIT valuesChanged();
    }
}

void Command::stop(const QString &error)
{
    m_process->deleteLater();
    m_process = nullptr;
    addBusy(-1);
    setErrorText(error);
    Q_EMIT runningChanged();
}

void Command::run(const QStringList &arguments)
{
    if (m_process) {
        return;
    }
    setErrorText(QString());
    m_pending.clear();
    m_lastMessage.clear();
    m_lines.clear();
    m_values.clear();
    Q_EMIT valuesChanged();

    m_process = new QProcess(this);
    m_process->setProcessChannelMode(QProcess::MergedChannels);
    connect(m_process, &QProcess::readyRead, this, [this] {
        readLines(false);
    });
    connect(m_process, &QProcess::finished, this, [this](int exitCode, QProcess::ExitStatus exitStatus) {
        readLines(true);
        const bool normal = exitStatus == QProcess::NormalExit;
        if (normal && exitCode == 0) {
            stop(QString());
            Q_EMIT succeeded();
        } else if (m_asRoot && normal && (exitCode == s_pkexecDismissed || exitCode == s_pkexecNotAuthorized)) {
            stop(QString());
        } else {
            // The last line is where the commands explain why they stopped.
            // Their messages are in the translation catalog too; one that is
            // not there is shown in English.
            stop(m_lastMessage.isEmpty() ? i18n("%1 stopped without an explanation.", m_program)
                                         : i18n(m_lastMessage.toUtf8().constData()));
            Q_EMIT failed();
        }
        Q_EMIT finished();
    });
    connect(m_process, &QProcess::errorOccurred, this, [this](QProcess::ProcessError error) {
        if (error == QProcess::FailedToStart) {
            stop(i18n("Could not run %1.", m_program));
            Q_EMIT failed();
            Q_EMIT finished();
        }
    });
    addBusy(1);
    Q_EMIT runningChanged();
    const QString path = QStringLiteral("/usr/bin/") + m_program;
    if (m_asRoot) {
        m_process->start(QStringLiteral("pkexec"), QStringList{path} + arguments);
    } else {
        m_process->start(path, arguments);
    }
}
