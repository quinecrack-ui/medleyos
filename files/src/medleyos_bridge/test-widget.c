/* SPDX-License-Identifier: Apache-2.0
 *
 * A small translucent window at the bottom of the others, made and placed as
 * Rainmeter does with its skins.
 *
 * Usage: test-widget.exe [SECONDS]   60 by default */

#define UNICODE
#include <windows.h>
#include <stdlib.h>

static LRESULT CALLBACK procedure(HWND window, UINT message, WPARAM wp, LPARAM lp)
{
    if (message == WM_TIMER) DestroyWindow(window);
    if (message == WM_DESTROY) PostQuitMessage(0);
    return DefWindowProcW(window, message, wp, lp);
}

int WINAPI WinMain(HINSTANCE instance, HINSTANCE previous, char *arguments, int show)
{
    int seconds = atoi(arguments);
    WNDCLASSW class = {0};
    HWND window;
    MSG message;

    class.lpfnWndProc = procedure;
    class.hInstance = instance;
    class.hbrBackground = CreateSolidBrush(RGB(96, 64, 200));
    class.lpszClassName = L"MedleyOSTestWidget";
    RegisterClassW(&class);
    window = CreateWindowExW(WS_EX_TOOLWINDOW | WS_EX_LAYERED, class.lpszClassName, L"Test widget", WS_POPUP,
                             200, 200, 300, 150, NULL, NULL, instance, NULL);
    SetLayeredWindowAttributes(window, 0, 200, LWA_ALPHA);
    ShowWindow(window, SW_SHOWNOACTIVATE);
    SetWindowPos(window, HWND_BOTTOM, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE);
    SetTimer(window, 1, 1000 * (seconds ? seconds : 60), NULL);
    while (GetMessageW(&message, NULL, 0, 0) > 0) DispatchMessageW(&message);
    return 0;
}
