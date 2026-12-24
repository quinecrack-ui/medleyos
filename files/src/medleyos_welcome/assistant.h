// SPDX-License-Identifier: Apache-2.0
//
// What the first-boot assistant needs besides the medleyos-* commands: when
// to open, restarting the computer and opening other programs.

#pragma once

#include <QObject>
#include <QStringList>
#include <qqmlregistration.h>

class Assistant : public QObject
{
    Q_OBJECT
    QML_ELEMENT
    QML_SINGLETON

    // Opened by itself after the restart that turns on anti-cheat support, to
    // check the requirements.
    Q_PROPERTY(bool resumeAntiCheat READ resumeAntiCheat CONSTANT)
    // Number of commands running that would be interrupted by closing.
    Q_PROPERTY(int busy READ busy NOTIFY busyChanged)

public:
    explicit Assistant(QObject *parent = nullptr);
    ~Assistant() override;

    // Decides, at login, if there is something to show. Also remembers that
    // the assistant has been opened. Call it once, before loading the window.
    static bool shouldOpen(bool autostart);
    static void addBusy(int change);

    bool resumeAntiCheat() const;
    int busy() const;

    // Opens the assistant again after the next restart, on the anti-cheat page.
    Q_INVOKABLE void rememberAntiCheat();
    // Logs out and restarts the computer without asking again.
    Q_INVOKABLE void restart();
    Q_INVOKABLE void launch(const QString &program, const QStringList &arguments = {});

Q_SIGNALS:
    void busyChanged();
    void restartFailed();
};
