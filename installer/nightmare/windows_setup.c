// Single-file x64 installer. The executable contains a private Python runtime
// and the same ZIP, installer and checksums used by the console distribution.
#define _UNICODE
#include <windows.h>
#include <objbase.h>
#include <stdio.h>
#include <wchar.h>
#include "resources.h"

static int unpack(const wchar_t *path, int index) {
    HRSRC entry = FindResourceW(NULL, MAKEINTRESOURCEW(100 + index), RT_RCDATA);
    if (!entry) return 0;
    HGLOBAL part = LoadResource(NULL, entry);
    if (!part) return 0;
    void *bytes = LockResource(part);
    DWORD size = SizeofResource(NULL, entry), written = 0;
    if (!bytes || !size) return 0;
    HANDLE f = CreateFileW(path, GENERIC_WRITE, 0, NULL, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, NULL);
    if (f == INVALID_HANDLE_VALUE) return 0;
    int ok = WriteFile(f, bytes, size, &written, NULL) && written == size;
    CloseHandle(f);
    return ok;
}

static int install(void) {
    GUID id;
    wchar_t tmp[MAX_PATH], folder[MAX_PATH], suffix[50], path[MAX_PATH], python[MAX_PATH];
    DWORD n = GetTempPathW(MAX_PATH, tmp);
    if (!n || n >= MAX_PATH || CoCreateGuid(&id) != S_OK || !StringFromGUID2(&id, suffix, 50))
        return 2;
    if (swprintf(folder, MAX_PATH, L"%lsNightmare-%ls", tmp, suffix) < 0 ||
        wcslen(folder) + 100 >= MAX_PATH || !CreateDirectoryW(folder, NULL))
        return 2;

    DWORD result = 2;
    for (int i = 0; names[i]; ++i) {
        swprintf(path, MAX_PATH, L"%ls\\%ls", folder, names[i]);
        if (!unpack(path, i)) goto done;
    }
    swprintf(python, MAX_PATH, L"%ls\\python.exe", folder);
    // Preserve the user's original quoting for paths containing spaces.
    const wchar_t *tail = GetCommandLineW();
    int quoted = 0;
    while (*tail) {
        if (*tail == L'"') quoted = !quoted;
        if (!quoted && (*tail == L' ' || *tail == 9)) break;
        ++tail;
    }
    wchar_t cmd[32768];
    if (swprintf(cmd, 32768, L"\"%ls\" -I -B -X utf8 \"%ls\\instalar.py\" instalar --pacote \"%ls\\%ls\"%ls",
                 python, folder, folder, names[0], tail) < 0) goto done;
    STARTUPINFOW startup = {0};
    startup.cb = sizeof(startup);
    PROCESS_INFORMATION child = {0};
    if (CreateProcessW(python, cmd, NULL, NULL, TRUE, 0, NULL, folder, &startup, &child)) {
        WaitForSingleObject(child.hProcess, INFINITE);
        GetExitCodeProcess(child.hProcess, &result);
        CloseHandle(child.hThread);
        CloseHandle(child.hProcess);
    }
done:
    for (int i = 0; names[i]; ++i) {
        swprintf(path, MAX_PATH, L"%ls\\%ls", folder, names[i]);
        DeleteFileW(path);
    }
    RemoveDirectoryW(folder);
    return result;
}

int wmain(int argc, wchar_t **argv) {
    (void)argv;
    SetConsoleOutputCP(CP_UTF8);
    puts("Nightmare Edition  /  Windows x64");
    puts("Preparando o instalador...");
    fflush(stdout);
    int code = install();
    if (code) fprintf(stderr, "Instalacao interrompida (codigo %d).\n", code);
    if (argc == 1) {
        puts("Pressione Enter para sair.");
        getchar();
    }
    return code;
}
