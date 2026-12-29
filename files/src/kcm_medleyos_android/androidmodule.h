// SPDX-License-Identifier: Apache-2.0
//
// System Settings module for Android apps. It does not change the system
// itself: it runs /usr/bin/medleyos-android, which holds all the logic, so
// that the command and the module always behave the same way.

#pragma once

#include <KQuickConfigModule>

class AndroidModule : public KQuickConfigModule
{
    Q_OBJECT

    // From `medleyos-android status --machine`. loaded is false until the
    // first read works.
    Q_PROPERTY(bool loaded READ loaded NOTIFY stateChanged)
    Q_PROPERTY(bool ready READ ready NOTIFY stateChanged)
    Q_PROPERTY(bool armOn READ armOn NOTIFY stateChanged)
    // True while the command is running, and while it is changing something.
    Q_PROPERTY(bool busy READ busy NOTIFY busyChanged)
    Q_PROPERTY(bool changing READ changing NOTIFY busyChanged)
    // Last error to show to the user, or empty.
    Q_PROPERTY(QString errorText READ errorText NOTIFY errorTextChanged)

public:
    AndroidModule(QObject *parent, const KPluginMetaData &data);

    bool loaded() const;
    bool ready() const;
    bool armOn() const;
    bool busy() const;
    bool changing() const;
    QString errorText() const;

    // Reads the state again.
    Q_INVOKABLE void refresh();
    // Installs or removes the translator for ARM apps. Asks for the password.
    Q_INVOKABLE void setArm(bool on);
    // Opens the first-boot assistant, which sets Android up.
    Q_INVOKABLE void openAssistant();

Q_SIGNALS:
    void stateChanged();
    void busyChanged();
    void errorTextChanged();
    // Emitted after every read, also when nothing changed, so that the switch
    // can return to the real state after a cancelled password prompt.
    void stateRefreshed();

private:
    void setBusy(bool busy, bool changing = false);
    void setErrorText(const QString &text);

    bool m_loaded = false;
    bool m_ready = false;
    bool m_armOn = false;
    bool m_busy = false;
    bool m_changing = false;
    QString m_errorText;
};
