/**
 * DigimonDataSquad-Recomp.exe: a entrada do pacote de Windows.
 *
 * Abre o launcher (launcher\dwds_launcher.py) com o Python embutido do pacote
 * (python\pythonw.exe, sem janela de console) e repassa os argumentos. Define
 * DWDS_PACKAGED (dados do usuário em %APPDATA%\dwds-recomp) e DWDS_APP_DIR (onde
 * está o executável do jogo). Sai com o código de saída do launcher.
 *
 * Compilado pelo scripts/package_win.sh (llvm-mingw, -municode -mwindows).
 */
#include <windows.h>
#include <wchar.h>

int WINAPI wWinMain(HINSTANCE inst, HINSTANCE prev, PWSTR args, int show)
{
    static wchar_t dir[32768], path[32768], cmd[32768 + 1024];
    STARTUPINFOW si;
    PROCESS_INFORMATION pi;
    DWORD rc = 1, n;
    wchar_t *slash;

    (void)inst; (void)prev; (void)show;
    n = GetModuleFileNameW(NULL, dir, 32767);
    slash = n ? wcsrchr(dir, L'\\') : NULL;
    if (!slash)
        return 1;
    *slash = 0;

    swprintf(path, 32768, L"%ls\\game", dir);
    SetEnvironmentVariableW(L"DWDS_APP_DIR", path);
    SetEnvironmentVariableW(L"DWDS_PACKAGED", L"1");
    /* O pacote usa só o que traz: nada do Python instalado na máquina. */
    SetEnvironmentVariableW(L"PYTHONHOME", NULL);
    SetEnvironmentVariableW(L"PYTHONPATH", NULL);

    swprintf(path, 32768, L"%ls\\python\\pythonw.exe", dir);
    swprintf(cmd, 32768 + 1024, L"\"%ls\" \"%ls\\launcher\\dwds_launcher.py\" %ls",
             path, dir, args ? args : L"");

    memset(&si, 0, sizeof si);
    si.cb = sizeof si;
    if (!CreateProcessW(path, cmd, NULL, NULL, FALSE, 0, NULL, dir, &si, &pi)) {
        MessageBoxW(NULL,
                    L"Não foi possível abrir o launcher (python\\pythonw.exe).\n"
                    L"Extraia o .zip inteiro antes de abrir.\n\n"
                    L"Could not start the launcher (python\\pythonw.exe).\n"
                    L"Extract the whole .zip before opening.",
                    L"Digimon World Data Squad - Recomp", MB_ICONERROR);
        return 1;
    }
    WaitForSingleObject(pi.hProcess, INFINITE);
    GetExitCodeProcess(pi.hProcess, &rc);
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    return (int)rc;
}
