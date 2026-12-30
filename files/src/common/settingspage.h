// SPDX-License-Identifier: Apache-2.0
//
// Base of the MedleyOS pages in System Settings that have no code of their
// own: Installed Apps, App Icons, Windows Programs, Android Apps, Games, Virus
// Protection and Wallpaper Engine. Their ui/main.qml reads and changes everything with Command.

#pragma once

#include <KQuickConfigModule>

#include <QStringList>

class SettingsPage : public KQuickConfigModule
{
    Q_OBJECT

public:
    SettingsPage(QObject *parent, const KPluginMetaData &data);

    // Logs out and restarts the computer without asking again.
    Q_INVOKABLE void restart();
    Q_INVOKABLE void launch(const QString &program, const QStringList &arguments = {});
};
