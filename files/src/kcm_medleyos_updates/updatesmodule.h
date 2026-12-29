// SPDX-License-Identifier: Apache-2.0
//
// System Settings page for MedleyOS updates. It does not change the system
// itself: it runs /usr/bin/medleyos-update, which holds all the logic, so
// that the command and the page always behave the same way.

#pragma once

#include <KQuickConfigModule>

#include <QTimer>
#include <QVariantList>

class UpdatesModule : public KQuickConfigModule
{
    Q_OBJECT

    // State printed by `medleyos-update --machine`: "ready", "switched",
    // "installing", "available", "current" or "unknown". Empty until the first read.
    Q_PROPERTY(QString state READ state NOTIFY stateChanged)
    // Build date of the available update, in the user's format, or empty.
    Q_PROPERTY(QString date READ date NOTIFY stateChanged)
    // Version number of the available update, such as "2.19", or empty.
    Q_PROPERTY(QString number READ number NOTIFY stateChanged)
    // Whether the available update is a version the user went back from.
    Q_PROPERTY(bool kept READ kept NOTIFY stateChanged)
    // Versions installed until now. Each one is a map with the keys name, date
    // (in the user's format, or empty), number (or empty), booted, next and
    // download (it is no longer on the disk).
    Q_PROPERTY(QVariantList versions READ versions NOTIFY versionsChanged)
    // What is running: "", "checking", "installing" or "switching".
    Q_PROPERTY(QString task READ task NOTIFY taskChanged)
    // Last error to show to the user, or empty.
    Q_PROPERTY(QString errorText READ errorText NOTIFY errorTextChanged)

public:
    UpdatesModule(QObject *parent, const KPluginMetaData &data);
    ~UpdatesModule() override;

    QString state() const;
    QString date() const;
    QString number() const;
    bool kept() const;
    QVariantList versions() const;
    QString task() const;
    QString errorText() const;

    // Asks the image registry whether there is an update. Installs nothing.
    Q_INVOKABLE void check();
    // Installs the update for the next restart. Asks for the password.
    Q_INVOKABLE void install();
    // Makes a version of the list start after the next restart, downloading it
    // if needed. Asks for the password.
    Q_INVOKABLE void rollback(const QString &name);
    // Logs out and restarts the computer without asking again.
    Q_INVOKABLE void restartNow();

Q_SIGNALS:
    void stateChanged();
    void versionsChanged();
    void taskChanged();
    void errorTextChanged();
    // A check the user started found an update.
    void updateFound();
    // An update was installed, or another version chosen, and needs a restart.
    void restartNeeded();

private:
    void setTask(const QString &task);
    void setErrorText(const QString &text);
    void setState(const QString &state, const QString &date, bool kept, const QString &number);
    // Runs `medleyos-update ACTION --machine` and stores what it prints. With
    // announce, says so if a restart is needed.
    void readState(const QString &action, bool announce = false);
    // Runs `pkexec medleyos-update ARGUMENTS` and reads the state again.
    void runAsRoot(const QString &task, const QStringList &arguments);

    QString m_state;
    QString m_date;
    QString m_number;
    bool m_kept = false;
    QVariantList m_versions;
    QString m_task;
    QString m_errorText;
    // Looks again while an update started elsewhere is being installed.
    QTimer m_pollTimer;
};
