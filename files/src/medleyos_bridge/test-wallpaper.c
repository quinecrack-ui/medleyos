/* SPDX-License-Identifier: Apache-2.0
 *
 * Does what animated wallpapers do in Windows: asks Progman for the window
 * behind the icons, puts its own window there and draws in it.
 *
 * With "minimized", the window starts so, like the video player of Lively.
 *
 * Usage: test-wallpaper.exe [minimized] [SECONDS]   60 by default. The exit
 * code is 3 if there is no WorkerW window. */

#define UNICODE
#include <windows.h>
#include <stdlib.h>
#include <string.h>

static HWND worker;

static BOOL CALLBACK look(HWND window, LPARAM unused)
{
    if (FindWindowExW(window, NULL, L"SHELLDLL_DefView", NULL))
        worker = FindWindowExW(NULL, window, L"WorkerW", NULL);
    return TRUE;
}

static LRESULT CALLBACK procedure(HWND window, UINT message, WPARAM wp, LPARAM lp)
{
    static int step;
    RECT rect;

    switch (message)
    {
    case WM_TIMER:
        if (wp == 1)
        {
            step++;
            InvalidateRect(window, NULL, FALSE);
        }
        else DestroyWindow(window);
        return 0;
    case WM_PAINT:
    {
        PAINTSTRUCT paint;
        HDC dc = BeginPaint(window, &paint);
        HBRUSH back = CreateSolidBrush(RGB(0, 128, 128)), front = CreateSolidBrush(RGB(255, 192, 0));

        GetClientRect(window, &rect);
        FillRect(dc, &rect, back);
        rect.left = step * 20 % max(rect.right - 200, 1);
        rect.right = rect.left + 200;
        rect.top = rect.bottom / 2 - 100;
        rect.bottom = rect.top + 200;
        FillRect(dc, &rect, front);
        DeleteObject(back);
        DeleteObject(front);
        EndPaint(window, &paint);
        return 0;
    }
    case WM_DESTROY:
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProcW(window, message, wp, lp);
}

int WINAPI WinMain(HINSTANCE instance, HINSTANCE previous, char *arguments, int show)
{
    WNDCLASSW class = {0};
    HWND window, progman = FindWindowW(L"Progman", NULL);
    const char *number = strpbrk(arguments, "0123456789");
    int seconds = number ? atoi(number) : 0;
    DWORD_PTR result;
    MSG message;
    RECT rect;

    SendMessageTimeoutW(progman, 0x052C, 0xD, 1, SMTO_NORMAL, 1000, &result);
    EnumWindows(look, 0);
    if (!worker) return 3;

    class.lpfnWndProc = procedure;
    class.hInstance = instance;
    class.lpszClassName = L"MedleyOSTestWallpaper";
    RegisterClassW(&class);
    GetWindowRect(worker, &rect);
    window = CreateWindowExW(0, class.lpszClassName, L"Test wallpaper", WS_POPUP | WS_VISIBLE, 0, 0,
                             rect.right - rect.left, rect.bottom - rect.top, NULL, NULL, instance, NULL);
    if (strstr(arguments, "minimized")) ShowWindow(window, SW_SHOWMINNOACTIVE);
    SetParent(window, worker);
    SetWindowPos(window, NULL, 0, 0, rect.right - rect.left, rect.bottom - rect.top, SWP_NOZORDER | SWP_NOACTIVATE);
    SetTimer(window, 1, 100, NULL);
    SetTimer(window, 2, 1000 * (seconds ? seconds : 60), NULL);
    while (GetMessageW(&message, NULL, 0, 0) > 0) DispatchMessageW(&message);
    return 0;
}
