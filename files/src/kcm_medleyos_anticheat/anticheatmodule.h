// SPDX-License-Identifier: Apache-2.0
//
// System Settings module for Easy Anti-Cheat support. It does not change the
// system itself: it runs /usr/bin/medleyos-anticheat, which holds all the
// logic, so that the command and the module always behave the same way.

#pragma once

#include <KQuickConfigModule>

class QProcess;

class AntiCheatModule : public KQuickConfigModule
{
    Q_OBJECT

    // State of the kernel arguments, as printed by
    // `medleyos-anticheat status --machine`: "on", "off" or "partial".
    // Empty until the first read finishes.
    Q_PROPERTY(QString nowState READ nowState NOTIFY stateChanged)
    Q_PROPERTY(QString nextState READ nextState NOTIFY stateChanged)
    // Why turning support on is not possible, as a code from the command
    // (secure-boot-nvidia, unsigned-modules, iommu-off), or empty.
    Q_PROPERTY(QString blocker READ blocker NOTIFY stateChanged)
    // True while the command is running.
    Q_PROPERTY(bool busy READ busy NOTIFY busyChanged)
    // Last error to show to the user, or empty.
    Q_PROPERTY(QString errorText READ errorText NOTIFY errorTextChanged)

public:
    AntiCheatModule(QObject *parent, const KPluginMetaData &data);
    ~AntiCheatModule() override;

    QString nowState() const;
    QString nextState() const;
    QString blocker() const;
    bool busy() const;
    QString errorText() const;

    // Reads the state again.
    Q_INVOKABLE void refresh();
    // Turns support on or off for the next boot. Asks for the password.
    Q_INVOKABLE void setSupport(bool enabled);
    // Logs out and restarts the computer without asking again.
    Q_INVOKABLE void restartNow();
    // Opens medleyos-check-anticheat in Konsole.
    Q_INVOKABLE void checkRequirements();

Q_SIGNALS:
    void stateChanged();
    void busyChanged();
    void errorTextChanged();
    // Emitted after every read, also when nothing changed, so that the switch
    // can return to the real state after a cancelled password prompt.
    void stateRefreshed();
    // Emitted after a change that needs a restart to take effect.
    void restartNeeded();

private:
    void setBusy(bool busy);
    void setErrorText(const QString &text);
    void readStatus(bool afterChange);

    QString m_nowState;
    QString m_nextState;
    QString m_blocker;
    QString m_errorText;
    bool m_busy = false;
};
