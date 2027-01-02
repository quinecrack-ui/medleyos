/* SPDX-License-Identifier: Apache-2.0
 *
 * medleyos-bridge.exe: the desktop of Windows for the programs that draw on it.
 *
 *   medleyos-bridge.exe PIPE PROGRAM [ARGUMENTS]
 *
 * Runs PROGRAM in Wine, after making what Explorer has in Windows and Wine
 * does not:
 *
 *   - The window "Progman" and its message 0x052C, which makes two windows of
 *     the class "WorkerW". Animated wallpapers put their window in the second.
 *   - Bars docked to an edge (SHAppBarMessage). Wine keeps the list of bars,
 *     but it does not tell the Linux desktop. This program gets the messages
 *     first, passes them on, and takes note.
 *   - Widgets: windows without a title bar that a program sends below the
 *     desktop window, such as those of Rainmeter. Those that it does not send
 *     there are left to the window manager too, or they would be always on top.
 *   - The font that Wine uses when a program asks for one that is not there.
 *
 * It cannot change the X11 properties of those windows from here, so it writes
 * one line for each to PIPE, a FIFO that x11.py reads in the same sandbox:
 *
 *   wallpaper XID | bar XID EDGE | widget XID | tool XID | normal XID
 *
 * There is one desktop for all the programs that are open, and each of them has
 * its own x11.py. The one of the first program is used, and that of a later one
 * if the first is no longer there (see take_pipe()).
 *
 * Only documented functions of Windows are used, and three details of Wine:
 * the property with the X11 window, the class "WineAppBar" with its message,
 * and the "system process" that ends with the last program. See
 * docs/decisions.md, "Desktop bridge".
 */

#include <windows.h>
#include <shellapi.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define SERVER L"MedleyOSBridge"
#define SERVE L"--serve"
#define MAX_WINDOWS 256
#define TICK 500 /* ms */

static HWND progman, defview, icons, wallpaper;
static HANDLE pipe_file = INVALID_HANDLE_VALUE;
static WCHAR pipe_path[200];
static DWORD explorer_process;
static BOOL wallpaper_shown;

static void say(const char *format, ...)
{
    char text[512];
    DWORD written;
    va_list list;
    int length;

    va_start(list, format);
    length = vsnprintf(text, sizeof(text), format, list);
    va_end(list);
    if (length > 0)
        WriteFile(GetStdHandle(STD_ERROR_HANDLE), text, min(length, (int)sizeof(text) - 1), &written, NULL);
}

/* --- What x11.py has to do --- */

static unsigned long x11_window(HWND window)
{
    return (unsigned long)(ULONG_PTR)GetPropW(window, L"__wine_x11_whole_window");
}

static BOOL tell(const char *what, HWND window, int edge)
{
    unsigned long xid = x11_window(window);
    char line[64];
    DWORD written;

    if (!xid) return FALSE;
    if (edge >= 0) snprintf(line, sizeof(line), "%s %lu %d\n", what, xid, edge);
    else snprintf(line, sizeof(line), "%s %lu\n", what, xid);
    say("medleyos-bridge: %s", line);
    WriteFile(pipe_file, line, strlen(line), &written, NULL);
    return TRUE;
}

static void open_pipe(const WCHAR *path)
{
    WCHAR name[MAX_PATH];

    lstrcpynW(pipe_path, path, ARRAYSIZE(pipe_path));
    swprintf(name, ARRAYSIZE(name), L"\\\\?\\unix%ls", path);
    pipe_file = CreateFileW(name, GENERIC_WRITE, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_EXISTING, 0, NULL);
    if (pipe_file == INVALID_HANDLE_VALUE) say("medleyos-bridge: could not open the pipe (%lu)\n", GetLastError());
}

/* --- Windows of other programs --- */

enum kind { BAR, WIDGET, TOOL };
static const char *const names[] = {"bar", "widget", "tool"};

static struct entry
{
    HWND window;
    enum kind kind;
    int edge;        /* -1 until the bar has a place */
    unsigned long told; /* X11 window that x11.py knows, or 0 */
} entries[MAX_WINDOWS];
static int count;

static struct entry *find(HWND window)
{
    for (int i = 0; i < count; i++)
        if (entries[i].window == window) return &entries[i];
    return NULL;
}

static struct entry *add(HWND window, enum kind kind)
{
    struct entry *entry = find(window);

    if (!entry)
    {
        if (count == MAX_WINDOWS) return NULL;
        entry = &entries[count++];
    }
    entry->window = window;
    entry->kind = kind;
    entry->edge = -1;
    entry->told = 0;
    return entry;
}

static void forget(struct entry *entry)
{
    *entry = entries[--count];
}

static BOOL is_popup(HWND window)
{
    return (GetWindowLongW(window, GWL_STYLE) & WS_CAPTION) != WS_CAPTION;
}

#define KEEP (SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_ASYNCWINDOWPOS)

/* Tells x11.py what a window is.
 *
 * When a window moves or appears, Wine decides whether the window manager can
 * touch it, and leaves out popups without WS_SYSMENU. In a window without a
 * title, that style changes nothing else. SetWindowPos makes Wine decide again
 * if the window is already on the screen. */
static void mark(struct entry *entry)
{
    HWND window = entry->window;

    /* The next tick tries again. The style of a hidden window is not touched:
     * if the program shows it at the same time, that change would be lost. */
    if (!IsWindowVisible(window) || IsHungAppWindow(window)) return;
    SetWindowLongW(window, GWL_STYLE, GetWindowLongW(window, GWL_STYLE) | WS_SYSMENU);
    if (tell(names[entry->kind], window, entry->edge)) entry->told = x11_window(window);
    Sleep(50); /* for x11.py, before the window manager sees the window */
    SetWindowPos(window, NULL, 0, 0, 0, 0, KEEP | SWP_FRAMECHANGED);
    /* What it had drawn is lost when Wine makes it a normal window of X11. */
    RedrawWindow(window, NULL, NULL, RDW_INVALIDATE | RDW_ERASE | RDW_FRAME | RDW_ALLCHILDREN);
}

/* --- Bars ---
 *
 * They have a thread of their own, bar_thread(). The program waits for the
 * answer to its message without attending to anything else, so a call here that
 * needs it, such as SetWindowLong or ShowWindow, would block both for ever.
 * This thread only tells the main one (WM_BAR) what happened. */

#define WM_BAR (WM_APP + 1)
#define REMOVED ((LPARAM)-2)
#define NEW ((LPARAM)-1) /* or the edge */

/* The message that shell32 of Wine sends to the window "WineAppBar" of its
 * Explorer (dlls/shell32/appbar.c). If a version of Wine changes it, the size
 * is another one, and the message is only passed on. */
struct bar_message
{
    ULONG map;
    DWORD process;
    LONG window;
    UINT callback, edge;
    RECT rect;
    ULONGLONG parameter;
};

static struct { HMONITOR monitor; RECT area; } areas[16];
static int area_count;
static HWND bars[64]; /* only for bar_thread() */
static int bar_count;

/* What KWin says now (_NET_WORKAREA), which x11.py keeps in a file. Wine reads
 * it only when it starts, and with Rainmeter open it can be from hours ago. */
static BOOL read_desktop_area(RECT *area)
{
    WCHAR name[MAX_PATH];
    char text[100];
    DWORD length = 0;
    int x, y, width, height, screen_width, screen_height;
    int left = GetSystemMetrics(SM_XVIRTUALSCREEN), top = GetSystemMetrics(SM_YVIRTUALSCREEN);
    HANDLE file;

    swprintf(name, ARRAYSIZE(name), L"\\\\?\\unix%ls.area", pipe_path);
    file = CreateFileW(name, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL,
                       OPEN_EXISTING, 0, NULL);
    if (file == INVALID_HANDLE_VALUE) return FALSE;
    if (!ReadFile(file, text, sizeof(text) - 1, &length, NULL)) length = 0;
    CloseHandle(file);
    text[length] = 0;
    if (sscanf(text, "%d %d %d %d %d %d", &x, &y, &width, &height, &screen_width, &screen_height) != 6
        || screen_width <= 0 || screen_height <= 0) return FALSE;
    /* Wine can have another scale. */
    screen_width = MulDiv(GetSystemMetrics(SM_CXVIRTUALSCREEN), 1000, screen_width);
    screen_height = MulDiv(GetSystemMetrics(SM_CYVIRTUALSCREEN), 1000, screen_height);
    SetRect(area, left + MulDiv(x, screen_width, 1000), top + MulDiv(y, screen_height, 1000),
            left + MulDiv(x + width, screen_width, 1000), top + MulDiv(y + height, screen_height, 1000));
    return TRUE;
}

static BOOL CALLBACK read_area(HMONITOR monitor, HDC dc, RECT *rect, LPARAM desktop)
{
    MONITORINFO info = {sizeof(info)};
    RECT area;

    if (area_count == ARRAYSIZE(areas) || !GetMonitorInfoW(monitor, &info)) return TRUE;
    if (desktop && IntersectRect(&area, &info.rcMonitor, (RECT *)desktop)) info.rcWork = area;
    areas[area_count].monitor = monitor;
    areas[area_count++].area = info.rcWork;
    return TRUE;
}

/* The part of each monitor that the panels of Plasma leave free. While there
 * is a bar of ours, its place is taken from there too, so it is not read again. */
static void read_areas(void)
{
    RECT desktop;

    for (int i = bar_count - 1; i >= 0; i--)
        if (!IsWindow(bars[i])) bars[i] = bars[--bar_count];
    if (bar_count) return;
    area_count = 0;
    EnumDisplayMonitors(NULL, NULL, read_area, read_desktop_area(&desktop) ? (LPARAM)&desktop : 0);
}

/* Moves a bar next to the panel of Plasma, if there is one on that edge. */
static void respect_panels(RECT *rect, UINT edge)
{
    HMONITOR monitor = MonitorFromRect(rect, MONITOR_DEFAULTTOPRIMARY);
    int width = rect->right - rect->left, height = rect->bottom - rect->top;
    RECT area;
    int i;

    for (i = 0; i < area_count && areas[i].monitor != monitor; i++) ;
    if (i == area_count) return;
    area = areas[i].area;
    if (edge == ABE_TOP || edge == ABE_BOTTOM)
    {
        rect->left = max(rect->left, area.left);
        rect->right = min(rect->right, area.right);
        if (edge == ABE_TOP)
        {
            rect->top = max(rect->top, area.top);
            rect->bottom = max(rect->bottom, rect->top + height);
        }
        else
        {
            rect->bottom = min(rect->bottom, area.bottom);
            rect->top = min(rect->top, rect->bottom - height);
        }
    }
    else
    {
        rect->top = max(rect->top, area.top);
        rect->bottom = min(rect->bottom, area.bottom);
        if (edge == ABE_LEFT)
        {
            rect->left = max(rect->left, area.left);
            rect->right = max(rect->right, rect->left + width);
        }
        else
        {
            rect->right = min(rect->right, area.right);
            rect->left = min(rect->left, rect->right - width);
        }
    }
}

static LRESULT bar_message(WPARAM wp, COPYDATASTRUCT *data)
{
    HWND explorer = FindWindowExW(HWND_MESSAGE, NULL, L"WineAppBar", NULL);
    struct bar_message *message = data->lpData;
    LRESULT result;
    HWND window;
    UINT edge;

    if (data->cbData != sizeof(*message)) return SendMessageW(explorer, WM_COPYDATA, wp, (LPARAM)data);
    window = (HWND)(LONG_PTR)message->window;
    edge = message->edge;
    if (data->dwData == ABM_NEW) read_areas();
    if ((data->dwData == ABM_QUERYPOS || data->dwData == ABM_SETPOS) && edge <= ABE_BOTTOM)
        respect_panels(&message->rect, edge);
    result = SendMessageW(explorer, WM_COPYDATA, wp, (LPARAM)data);

    switch (data->dwData)
    {
    case ABM_NEW:
        if (!IsWindow(window)) break;
        if (bar_count < (int)ARRAYSIZE(bars)) bars[bar_count++] = window;
        PostMessageW(progman, WM_BAR, (WPARAM)window, NEW);
        break;
    case ABM_SETPOS:
        if (edge <= ABE_BOTTOM) PostMessageW(progman, WM_BAR, (WPARAM)window, edge);
        break;
    case ABM_REMOVE:
        for (int i = bar_count - 1; i >= 0; i--)
            if (bars[i] == window) bars[i] = bars[--bar_count];
        PostMessageW(progman, WM_BAR, (WPARAM)window, REMOVED);
        break;
    }
    return result;
}

/* The same news, in the main thread. */
static void bar_changed(HWND window, LPARAM what)
{
    struct entry *entry = find(window);

    if (what == NEW)
    {
        if (IsWindow(window) && (entry = add(window, BAR))) mark(entry);
    }
    else if (!entry || entry->kind != BAR) return;
    else if (what == REMOVED)
    {
        tell("normal", window, -1);
        forget(entry);
    }
    else if (entry->edge != (int)what)
    {
        /* x11.py follows the window when it moves. It only needs the edge. */
        entry->edge = what;
        if (entry->told) tell("bar", window, entry->edge);
    }
}

static DWORD WINAPI bar_thread(void *ready)
{
    MSG message;

    /* FindWindow looks at normal windows before those for messages, so shell32
     * finds this one and not that of Explorer. */
    CreateWindowExW(0, L"WineAppBar", NULL, WS_POPUP, 0, 0, 0, 0, NULL, NULL, NULL, NULL);
    SetEvent(ready);
    while (GetMessageW(&message, NULL, 0, 0) > 0) DispatchMessageW(&message);
    return 0;
}

/* --- Wallpapers --- */

static BOOL has_visible_child(void)
{
    for (HWND child = GetWindow(wallpaper, GW_CHILD); child; child = GetWindow(child, GW_HWNDNEXT))
        if (GetWindowLongW(child, GWL_STYLE) & WS_VISIBLE) return TRUE;
    return FALSE;
}

static BOOL CALLBACK find_free_screen(HMONITOR monitor, HDC dc, RECT *screen, LPARAM result)
{
    RECT rect, both;

    for (HWND child = GetWindow(wallpaper, GW_CHILD); child; child = GetWindow(child, GW_HWNDNEXT))
        if (IsWindowVisible(child) && !IsIconic(child) && GetWindowRect(child, &rect)
            && IntersectRect(&both, &rect, screen)) return TRUE;
    *(RECT *)result = *screen;
    return FALSE;
}

/* Lively Wallpaper starts its video player minimized and then gives it the
 * size of a screen. In Windows that is enough to see it. In Wine a minimized
 * window ignores its new size, so it is restored here, on the first screen
 * that has no wallpaper. */
static void restore_minimized(void)
{
    for (HWND child = GetWindow(wallpaper, GW_CHILD); child; child = GetWindow(child, GW_HWNDNEXT))
    {
        RECT screen;

        if (!IsIconic(child)) continue;
        SetRectEmpty(&screen);
        EnumDisplayMonitors(NULL, NULL, find_free_screen, (LPARAM)&screen);
        if (IsRectEmpty(&screen)) continue;
        MapWindowPoints(NULL, wallpaper, (POINT *)&screen, 2);
        ShowWindowAsync(child, SW_SHOWNOACTIVATE);
        SetWindowPos(child, NULL, screen.left, screen.top, screen.right - screen.left, screen.bottom - screen.top,
                     SWP_NOZORDER | SWP_NOACTIVATE | SWP_ASYNCWINDOWPOS);
        return; /* the next one, when this has its place */
    }
}

/* A layered window without attributes is visible for the programs of Windows,
 * but Wine does not put it on the screen. That is the state of the wallpaper
 * window while it is empty, so that it does not cover the desktop of Plasma. */
static void show_wallpaper(BOOL show)
{
    LONG style = GetWindowLongW(wallpaper, GWL_EXSTYLE);

    ShowWindow(wallpaper, SW_HIDE);
    SetWindowLongW(wallpaper, GWL_EXSTYLE, show ? style & ~WS_EX_LAYERED : style | WS_EX_LAYERED);
    if (show) tell("wallpaper", wallpaper, -1);
    ShowWindow(wallpaper, SW_SHOWNA);
    wallpaper_shown = show;
}

/* WS_EX_TRANSPARENT: when the mouse is over a window, Wine puts it above those
 * that should cover it. Without this style the desktop would count as one of
 * them, since it is not on the screen, and widgets would leave the bottom. */
#define DESKTOP_STYLE (WS_EX_LAYERED | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW | WS_EX_TRANSPARENT)

static HWND make(const WCHAR *class, const WCHAR *title, DWORD ex_style, HWND parent)
{
    HWND window = CreateWindowExW(ex_style, class, title,
                                  (parent ? WS_CHILD : WS_POPUP) | WS_VISIBLE | WS_CLIPCHILDREN | WS_CLIPSIBLINGS,
                                  GetSystemMetrics(SM_XVIRTUALSCREEN), GetSystemMetrics(SM_YVIRTUALSCREEN),
                                  GetSystemMetrics(SM_CXVIRTUALSCREEN), GetSystemMetrics(SM_CYVIRTUALSCREEN),
                                  parent, NULL, GetModuleHandleW(NULL), NULL);
    if (!parent) SetWindowPos(window, HWND_BOTTOM, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE);
    return window;
}

/* Message 0x052C. From top to bottom, as in Windows before 11 24H2:
 *   WorkerW > SHELLDLL_DefView, WorkerW (for the wallpaper), Progman */
static void split_desktop(void)
{
    if (wallpaper) return;
    icons = make(L"WorkerW", L"", DESKTOP_STYLE, NULL);
    /* WS_SYSMENU: see mark(). */
    wallpaper = make(L"WorkerW", L"", DESKTOP_STYLE, NULL);
    SetWindowLongW(wallpaper, GWL_STYLE, GetWindowLongW(wallpaper, GWL_STYLE) | WS_SYSMENU);
    SetWindowPos(progman, HWND_BOTTOM, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE);
    SetParent(defview, icons);
    tell("wallpaper", wallpaper, -1); /* before anything can be seen */
}

/* --- Widgets --- */

static BOOL can_be_widget(HWND window)
{
    DWORD process;
    RECT rect;

    return IsWindowVisible(window) && is_popup(window) && !GetWindow(window, GW_OWNER)
           && GetWindowThreadProcessId(window, &process) && process != explorer_process
           && process != GetCurrentProcessId() && GetWindowRect(window, &rect) && !IsRectEmpty(&rect);
}

/* A widget that can be covered by other windows, but is not at the bottom: the
 * position "Normal" of Rainmeter. Wine keeps such a window from the window
 * manager, and then it is above all the others. Menus and tips are also popups
 * that Wine keeps, and have to stay so: they are topmost or have no name. */
static BOOL is_tool(HWND window)
{
    LONG style = GetWindowLongW(window, GWL_EXSTYLE);

    return (style & WS_EX_TOOLWINDOW) && !(style & (WS_EX_TOPMOST | WS_EX_NOACTIVATE))
           && GetWindowTextLengthW(window) && can_be_widget(window);
}

static void look_for_widgets(void)
{
    static BOOL keep[MAX_WINDOWS];
    struct { HWND window; enum kind kind; } found[64];
    HWND desktop = icons ? icons : progman, window = GetTopWindow(NULL);
    BOOL below = FALSE;
    int number = 0;

    memset(keep, 0, sizeof(keep));
    /* From top to bottom. Below the desktop window there are only those of a
     * program that asks for it (HWND_BOTTOM). The order can change meanwhile,
     * so there is a limit. */
    for (int i = 0; window && i < 4096; i++, window = GetWindow(window, GW_HWNDNEXT))
    {
        struct entry *entry = find(window);
        enum kind kind = below ? WIDGET : TOOL;

        if (window == desktop) below = TRUE;
        else if (entry && (entry->kind == BAR || !IsWindowVisible(window))) keep[entry - entries] = TRUE;
        else if (below ? can_be_widget(window) : is_tool(window))
        {
            if (entry && entry->kind == kind) keep[entry - entries] = TRUE;
            else if (number < (int)ARRAYSIZE(found))
            {
                if (entry) keep[entry - entries] = TRUE;
                found[number].window = window;
                found[number++].kind = kind;
            }
        }
    }
    for (int i = count - 1; i >= 0; i--)
        if (entries[i].kind != BAR && !keep[i])
        {
            tell("normal", entries[i].window, -1);
            forget(&entries[i]);
        }
    while (number--)
    {
        struct entry *entry = add(found[number].window, found[number].kind);
        if (entry) mark(entry);
    }
}

static void tick(void)
{
    for (int i = count - 1; i >= 0; i--)
    {
        if (!IsWindow(entries[i].window)) forget(&entries[i]);
        /* Wine can make the X11 window of a hidden one later, or make it again. */
        else if (entries[i].told != x11_window(entries[i].window)) mark(&entries[i]);
    }
    if (wallpaper) restore_minimized();
    if (wallpaper && has_visible_child() != wallpaper_shown) show_wallpaper(!wallpaper_shown);
    look_for_widgets();
}

/* --- Tahoma ---
 *
 * DirectWrite of Wine uses it when a program asks for a font that is not
 * there, and draws no text if it does not find it either. The Wine of Bottles
 * has it (it is a free font made by Wine), but outside of the folder where
 * DirectWrite looks. */
static void add_font(const WCHAR *name, const WCHAR *file)
{
    static const WCHAR key[] = L"Software\\Microsoft\\Windows NT\\CurrentVersion\\Fonts";
    WCHAR source[MAX_PATH] = L"", target[MAX_PATH];
    DWORD length = GetEnvironmentVariableW(L"WINEDATADIR", source, MAX_PATH);

    if (!length || length + 32 > MAX_PATH || wcsncmp(source, L"\\??\\", 4)) return;
    source[1] = '\\'; /* the form that Windows programs can use */
    wcscat(wcscat(source, L"\\fonts\\"), file);
    GetWindowsDirectoryW(target, MAX_PATH - 32);
    wcscat(wcscat(target, L"\\Fonts\\"), file);
    CopyFileW(source, target, TRUE); /* not if it is there */
    if (GetFileAttributesW(target) != INVALID_FILE_ATTRIBUTES
        && RegGetValueW(HKEY_LOCAL_MACHINE, key, name, RRF_RT_REG_SZ, NULL, NULL, NULL))
        RegSetKeyValueW(HKEY_LOCAL_MACHINE, key, name, REG_SZ, file, (lstrlenW(file) + 1) * sizeof(*file));
}

/* Says if x11.py is there. The pipe does not say it: Wine opens it to read too.
 * To an empty line, x11.py answers with a file. */
static BOOL pipe_works(void)
{
    WCHAR answer[MAX_PATH];
    DWORD written;

    swprintf(answer, ARRAYSIZE(answer), L"\\\\?\\unix%ls.ok", pipe_path);
    DeleteFileW(answer);
    if (!WriteFile(pipe_file, "\n", 1, &written, NULL)) return FALSE;
    for (int i = 0; i < 60; i++)
    {
        if (DeleteFileW(answer)) return TRUE;
        Sleep(50);
    }
    return FALSE;
}

/* Another program was opened, with its own x11.py. It takes the place of the one
 * in use if that one ended before its program. Wine does not end with it. */
static void take_pipe(const WCHAR *path)
{
    if (pipe_works()) return;
    CloseHandle(pipe_file);
    open_pipe(path);
    say("medleyos-bridge: new pipe\n");
    for (int i = 0; i < count; i++) entries[i].told = 0; /* tick() tells them again */
    if (wallpaper) show_wallpaper(wallpaper_shown);
}

/* --- Windows of the desktop --- */

static LRESULT CALLBACK procedure(HWND window, UINT message, WPARAM wp, LPARAM lp)
{
    WCHAR class[32];

    GetClassNameW(window, class, ARRAYSIZE(class));
    if (message == WM_COPYDATA && !lstrcmpW(class, L"WineAppBar"))
        return bar_message(wp, (COPYDATASTRUCT *)lp);
    if (message == WM_COPYDATA && !lstrcmpW(class, SERVER))
    {
        take_pipe(((COPYDATASTRUCT *)lp)->lpData);
        return TRUE;
    }
    switch (message)
    {
    case 0x052C:
        if (window == progman) split_desktop();
        return 0;
    case WM_BAR:
        bar_changed((HWND)wp, lp);
        return 0;
    case WM_TIMER:
        tick();
        return 0;
    case WM_CLOSE: /* nobody can close the desktop */
        return 0;
    case WM_MOUSEACTIVATE:
        return MA_NOACTIVATE;
    case WM_DISPLAYCHANGE:
        if (window == progman)
        {
            HWND all[] = {progman, defview, icons, wallpaper};
            for (int i = 0; i < 4; i++)
                if (all[i])
                    SetWindowPos(all[i], NULL, GetSystemMetrics(SM_XVIRTUALSCREEN), GetSystemMetrics(SM_YVIRTUALSCREEN),
                                 GetSystemMetrics(SM_CXVIRTUALSCREEN), GetSystemMetrics(SM_CYVIRTUALSCREEN),
                                 SWP_NOZORDER | SWP_NOACTIVATE);
        }
        break;
    }
    return DefWindowProcW(window, message, wp, lp);
}

static HANDLE last_program_ended(void)
{
    /* ProcessWineMakeProcessSystem: Wine does not wait for this process, as it
     * does not for its Explorer, and sets the event when the others end. */
    LONG (WINAPI *set)(HANDLE, int, void *, ULONG) =
        (void *)GetProcAddress(GetModuleHandleW(L"ntdll.dll"), "NtSetInformationProcess");
    HANDLE event = NULL;

    if (!set || set(GetCurrentProcess(), 1000, &event, sizeof(event))) return NULL;
    return event;
}

static int serve(const WCHAR *path, const WCHAR *ready)
{
    static const WCHAR *const classes[] = {L"Progman", L"WorkerW", L"SHELLDLL_DefView", L"WineAppBar", SERVER};
    HANDLE ended, event;
    MSG message;

    GetWindowThreadProcessId(GetDesktopWindow(), &explorer_process); /* starts the Explorer of Wine */
    for (int i = 0; i < (int)ARRAYSIZE(classes); i++)
    {
        WNDCLASSW class = {0};
        class.lpfnWndProc = procedure;
        class.hInstance = GetModuleHandleW(NULL);
        class.hCursor = LoadCursorW(NULL, IDC_ARROW);
        class.hbrBackground = GetStockObject(BLACK_BRUSH);
        class.lpszClassName = classes[i];
        RegisterClassW(&class);
    }
    open_pipe(path);

    CreateWindowExW(0, SERVER, NULL, 0, 0, 0, 0, 0, HWND_MESSAGE, NULL, NULL, NULL);
    progman = make(L"Progman", L"Program Manager", DESKTOP_STYLE, NULL);
    defview = make(L"SHELLDLL_DefView", L"", 0, progman);
    SetTimer(progman, 1, TICK, NULL);
    event = CreateEventW(NULL, TRUE, FALSE, NULL);
    CloseHandle(CreateThread(NULL, 0, bar_thread, event, 0, NULL));
    WaitForSingleObject(event, 5000);

    add_font(L"Tahoma (TrueType)", L"tahoma.ttf");
    add_font(L"Tahoma Bold (TrueType)", L"tahomabd.ttf");
    ended = last_program_ended();
    if ((event = OpenEventW(EVENT_MODIFY_STATE, FALSE, ready))) SetEvent(event);
    if (!ended) return 1; /* without it, this process would never end */
    for (;;)
    {
        if (MsgWaitForMultipleObjects(1, &ended, FALSE, INFINITE, QS_ALLINPUT) == WAIT_OBJECT_0) return 0;
        while (PeekMessageW(&message, NULL, 0, 0, PM_REMOVE)) DispatchMessageW(&message);
    }
}

/* --- Starting the program --- */

/* Skips one argument of a command line, with the rules of Windows. */
static WCHAR *skip(WCHAR *text, WCHAR *copy, int size)
{
    BOOL quoted = FALSE;

    for (; *text && (quoted || (*text != ' ' && *text != '\t')); text++)
        if (*text == '"') quoted = !quoted;
        else if (copy && size > 1) *copy++ = *text, size--;
    if (copy) *copy = 0;
    while (*text == ' ' || *text == '\t') text++;
    return text;
}

static void start_server(const WCHAR *path)
{
    WCHAR self[MAX_PATH], name[64], command[3 * MAX_PATH];
    STARTUPINFOW startup = {sizeof(startup)};
    PROCESS_INFORMATION process;
    HANDLE wait[2];
    HWND server = FindWindowExW(HWND_MESSAGE, NULL, SERVER, NULL);

    if (server)
    {
        COPYDATASTRUCT data = {0, (lstrlenW(path) + 1) * sizeof(*path), (void *)path};
        SendMessageTimeoutW(server, WM_COPYDATA, 0, (LPARAM)&data, SMTO_NORMAL, 10000, NULL);
        return;
    }
    GetModuleFileNameW(NULL, self, ARRAYSIZE(self));
    swprintf(name, ARRAYSIZE(name), L"medleyos-bridge-%lu", GetCurrentProcessId());
    swprintf(command, ARRAYSIZE(command), L"\"%ls\" " SERVE L" \"%ls\" %ls", self, path, name);
    wait[0] = CreateEventW(NULL, TRUE, FALSE, name);
    startup.dwFlags = STARTF_USESTDHANDLES;
    startup.hStdInput = GetStdHandle(STD_INPUT_HANDLE);
    startup.hStdOutput = GetStdHandle(STD_OUTPUT_HANDLE);
    startup.hStdError = GetStdHandle(STD_ERROR_HANDLE);
    if (!CreateProcessW(self, command, NULL, NULL, TRUE, 0, NULL, L"C:\\", &startup, &process)) return;
    wait[1] = process.hProcess;
    /* If something goes wrong, the program opens without the bridge. */
    WaitForMultipleObjects(2, wait, FALSE, 10000);
    CloseHandle(process.hThread);
    CloseHandle(process.hProcess);
    CloseHandle(wait[0]);
}

int WINAPI wWinMain(HINSTANCE instance, HINSTANCE previous, WCHAR *unused, int show)
{
    WCHAR first[MAX_PATH], program[2 * MAX_PATH], folder[2 * MAX_PATH], *rest, *slash;
    SHELLEXECUTEINFOW info = {sizeof(info)};
    DWORD code = 0;

    rest = skip(GetCommandLineW(), NULL, 0);
    rest = skip(rest, first, ARRAYSIZE(first));
    rest = skip(rest, program, ARRAYSIZE(program));
    if (!lstrcmpW(first, SERVE)) return serve(program, rest);
    if (!*program)
    {
        say("Usage: medleyos-bridge.exe PIPE PROGRAM [ARGUMENTS]\n");
        return 2;
    }
    /* Open until this process ends. x11.py ends when nobody has it open, so that
     * of a program that does not need it ends with the program. */
    open_pipe(first);
    start_server(first);

    lstrcpyW(folder, program);
    if ((slash = wcsrchr(folder, '\\'))) slash[1] = 0;
    info.fMask = SEE_MASK_NOCLOSEPROCESS | SEE_MASK_FLAG_NO_UI | SEE_MASK_NOASYNC;
    info.lpFile = program;
    info.lpParameters = rest;
    info.lpDirectory = slash ? folder : NULL;
    info.nShow = show;
    if (!ShellExecuteExW(&info))
    {
        /* The launcher looks for this name to know that it did not open. */
        say("medleyos-bridge: ShellExecuteEx failed (%lu)\n", GetLastError());
        return 1;
    }
    if (!info.hProcess) return 0;
    WaitForSingleObject(info.hProcess, INFINITE);
    GetExitCodeProcess(info.hProcess, &code);
    return code;
}
