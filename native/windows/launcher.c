#define UNICODE
#define _UNICODE
#include <windows.h>
#include <stdio.h>
#include <wchar.h>
/* Console launcher only: no embedded interpreter, credentials or activation. */
int main(void) {
    WCHAR path[32768];
    DWORD n = GetModuleFileNameW(NULL, path, 32768);
    if (!n || n >= 32768) return 1;
    WCHAR *slash = wcsrchr(path, L'\\');
    if (!slash) return 1;
    *slash = 0;
    if (!SetCurrentDirectoryW(path) || GetFileAttributesW(L"backend\\server.py") == INVALID_FILE_ATTRIBUTES) {
        fputs("Extract the complete ZIP first. Keep this EXE beside the backend folder.\n", stderr);
        return 2;
    }
    puts("TTRL Pair Ladder - local paper-research backend launcher\n"
         "Requires Python 3.11+ and requirements.txt dependencies, owner-signed DEMO activation,\n"
         "installation key and operator credentials. This is not a standalone installer.\n"
         "After successful startup, open http://127.0.0.1:8787 in your browser.\n"
         "Real-money execution remains locked. Ctrl+C stops the console process.\n");
    WCHAR launcher[32768], local[32768], command[33000];
    DWORD count = GetWindowsDirectoryW(launcher, 32000);
    if (!count || count >= 32000) return 3;
    wcscat(launcher, L"\\py.exe");
    if (GetFileAttributesW(launcher) == INVALID_FILE_ATTRIBUTES) {
        count = GetEnvironmentVariableW(L"LOCALAPPDATA", local, 32000);
        if (!count || count >= 32000) return 3;
        swprintf(launcher, 32768, L"%ls\\Programs\\Python\\Launcher\\py.exe", local);
        if (GetFileAttributesW(launcher) == INVALID_FILE_ATTRIBUTES) {
            swprintf(launcher, 32768, L"%ls\\Microsoft\\WindowsApps\\py.exe", local);
        }
    }
    if (GetFileAttributesW(launcher) == INVALID_FILE_ATTRIBUTES) {
        fputs("Python launcher missing. Install Python with its Windows launcher.\n", stderr); return 3;
    }
    swprintf(command, 33000, L"\"%ls\" -3 -m backend.server --port 8787", launcher);
    STARTUPINFOW si = {0}; PROCESS_INFORMATION pi = {0}; si.cb = sizeof(si);
    if (!CreateProcessW(launcher, command, NULL, NULL, TRUE, 0, NULL, path, &si, &pi)) {
        fprintf(stderr, "Cannot start Python launcher (Windows error %lu). Install Python with py.exe.\n", GetLastError());
        return 3;
    }
    WaitForSingleObject(pi.hProcess, INFINITE);
    DWORD code = 1; GetExitCodeProcess(pi.hProcess, &code);
    CloseHandle(pi.hThread); CloseHandle(pi.hProcess);
    return (int)code;
}
