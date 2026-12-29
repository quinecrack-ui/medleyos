// SPDX-License-Identifier: Apache-2.0
//
// Runs one of the medleyos-* commands from QML and keeps what it prints. The
// first-boot assistant and the pages of System Settings share it. Its texts
// are in the catalog of each program.

#pragma once

#include <QObject>
#include <QProcess>
#include <QStringList>
#include <QVariantMap>
#include <qqmlregistration.h>

class Command : public QObject
{
    Q_OBJECT
    QML_ELEMENT

    // Name of the command in /usr/bin, for example "medleyos-android".
    Q_PROPERTY(QString program MEMBER m_program NOTIFY programChanged)
    // Run it as root with pkexec, which asks for the password.
    Q_PROPERTY(bool asRoot MEMBER m_asRoot NOTIFY asRootChanged)
    Q_PROPERTY(bool running READ running NOTIFY runningChanged)
    // The key=value lines printed so far. Repeated keys keep the last value;
    // all() returns every one.
    Q_PROPERTY(QVariantMap values READ values NOTIFY valuesChanged)
    // Why the last run failed, translated, or empty.
    Q_PROPERTY(QString errorText READ errorText NOTIFY errorTextChanged)

public:
    explicit Command(QObject *parent = nullptr);
    ~Command() override;

    // Called with 1 when any command starts and with -1 when it ends. The
    // assistant uses it to know if closing would interrupt something.
    static inline void (*onBusy)(int change) = nullptr;

    bool running() const;
    QVariantMap values() const;
    QString errorText() const;

    Q_INVOKABLE void run(const QStringList &arguments);
    Q_INVOKABLE QStringList all(const QString &key) const;

Q_SIGNALS:
    void programChanged();
    void asRootChanged();
    void runningChanged();
    void valuesChanged();
    void errorTextChanged();
    void succeeded();
    // Not emitted when the user closes the password prompt.
    void failed();
    // After any run, also a cancelled one.
    void finished();

private:
    static void addBusy(int change);
    void readLines(bool atEnd);
    void setErrorText(const QString &text);
    void stop(const QString &error);

    QString m_program;
    bool m_asRoot = false;
    QProcess *m_process = nullptr;
    QByteArray m_pending;
    QString m_lastMessage;
    QList<std::pair<QString, QString>> m_lines;
    QVariantMap m_values;
    QString m_errorText;
};
