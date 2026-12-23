// SPDX-License-Identifier: Apache-2.0
//
// System Settings page for MedleyOS updates. It does not change the system
// itself: it runs /usr/bin/medleyos-update, which holds all the logic, so
// that the command and the page always behave the same way.

#pragma once

#include <KQuickConfigModule>

#include <QTimer>

class UpdatesModule : public KQuickConfigModule
{
    Q_OBJECT

    // State printed by `medleyos-update --machine`: "ready", "installing",
    // "available", "current" or "unknown". Empty until the first read.
    Q_PROPERTY(QString state READ state NOTIFY stateChanged)
    // Build date of the available update, in the user's format, or empty.
    Q_PROPERTY(QString date READ date NOTIFY stateChanged)
    // What is running: "", "checking" or "installing".
    Q_PROPERTY(QString task READ task NOTIFY taskChanged)
    // Last error to show to the user, or empty.
    Q_PROPERTY(QString errorText READ errorText NOTIFY errorTextChanged)

public:
    UpdatesModule(QObject *parent, const KPluginMetaData &data);

    QString state() const;
    QString date() const;
    QString task() const;
    QString errorText() const;

    // Asks the image registry whether there is an update. Installs nothing.
    Q_INVOKABLE void check();
    // Installs the update for the next restart. Asks for the password.
    Q_INVOKABLE void install();
    // Logs out and restarts the computer without asking again.
    Q_INVOKABLE void restartNow();

Q_SIGNALS:
    void stateChanged();
    void taskChanged();
    void errorTextChanged();
    // A check the user started found an update.
    void updateFound();
    // An update was installed and needs a restart.
    void restartNeeded();

private:
    void setTask(const QString &task);
    void setErrorText(const QString &text);
    void setState(const QString &state, const QString &date);
    // Runs `medleyos-update ACTION --machine` and stores what it prints.
    void readState(const QString &action);

    QString m_state;
    QString m_date;
    QString m_task;
    QString m_errorText;
    // Looks again while an update started elsewhere is being installed.
    QTimer m_pollTimer;
};
