/* SPDX-License-Identifier: Apache-2.0
 *
 * A bar docked to an edge of the screen with SHAppBarMessage, which reserves
 * its place, as in the example of the documentation of Windows.
 *
 * Usage: test-bar.exe [top|bottom|left|right] [SECONDS]   top and 60 by default */

#define UNICODE
#include <windows.h>
#include <shellapi.h>
#include <stdlib.h>
#include <string.h>

#define THICK 40

static LRESULT CALLBACK procedure(HWND window, UINT message, WPARAM wp, LPARAM lp)
{
    if (message == WM_TIMER) DestroyWindow(window);
    if (message == WM_DESTROY)
    {
        APPBARDATA bar = {sizeof(bar), window};
        SHAppBarMessage(ABM_REMOVE, &bar);
        PostQuitMessage(0);
    }
    return DefWindowProcW(window, message, wp, lp);
}

int WINAPI WinMain(HINSTANCE instance, HINSTANCE previous, char *arguments, int show)
{
    static const char *const names[] = {"left", "top", "right", "bottom"}; /* ABE_LEFT is 0 */
    const char *number = strrchr(arguments, ' ');
    int seconds = atoi(number ? number : arguments);
    APPBARDATA bar = {sizeof(bar)};
    WNDCLASSW class = {0};
    RECT *rect = &bar.rc;
    MSG message;

    bar.uEdge = ABE_TOP;
    for (int i = 0; i < 4; i++)
        if (!strncmp(arguments, names[i], strlen(names[i]))) bar.uEdge = i;
    class.lpfnWndProc = procedure;
    class.hInstance = instance;
    class.hbrBackground = CreateSolidBrush(RGB(160, 32, 96));
    class.lpszClassName = L"MedleyOSTestBar";
    RegisterClassW(&class);
    bar.hWnd = CreateWindowExW(WS_EX_TOOLWINDOW | WS_EX_TOPMOST, class.lpszClassName, L"Test bar", WS_POPUP,
                               0, 0, 0, 0, NULL, NULL, instance, NULL);
    bar.uCallbackMessage = WM_USER;
    if (!SHAppBarMessage(ABM_NEW, &bar)) return 3;

    SetRect(rect, 0, 0, GetSystemMetrics(SM_CXSCREEN), GetSystemMetrics(SM_CYSCREEN));
    for (int i = 0; i < 2; i++) /* the answer can move only the outer edge */
    {
        if (bar.uEdge == ABE_TOP) rect->bottom = rect->top + THICK;
        if (bar.uEdge == ABE_BOTTOM) rect->top = rect->bottom - THICK;
        if (bar.uEdge == ABE_LEFT) rect->right = rect->left + THICK;
        if (bar.uEdge == ABE_RIGHT) rect->left = rect->right - THICK;
        if (!i) SHAppBarMessage(ABM_QUERYPOS, &bar);
    }
    SHAppBarMessage(ABM_SETPOS, &bar);
    MoveWindow(bar.hWnd, rect->left, rect->top, rect->right - rect->left, rect->bottom - rect->top, TRUE);
    ShowWindow(bar.hWnd, SW_SHOWNOACTIVATE);
    SetTimer(bar.hWnd, 1, 1000 * (seconds ? seconds : 60), NULL);
    while (GetMessageW(&message, NULL, 0, 0) > 0) DispatchMessageW(&message);
    return 0;
}
