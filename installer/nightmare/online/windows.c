// Native downloader. Only start the exact release pinned at build time.
#define COBJMACROS
#define _UNICODE
#include <windows.h>
#include <winhttp.h>
#include <wincrypt.h>
#include <shlobj.h>
#include <commctrl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>
#define DONE (WM_APP+1)
#define UPDATE (WM_APP+2)
#define TOTAL @SIZE@
static const wchar_t title[]=L"Nightmare Edition  /  Beta v0.1 r10";
static HWND localDiscs, keybox, desk, win, folder, pick, action, bar, label;
static wchar_t dest[MAX_PATH];
static BOOL busy, ready;
static wchar_t restoreKey[33];
static DWORD overallPercent;
static FILETIME started;
static ULONGLONG setupTime;
static HFONT font, heading;

// Store the icon with the installed game, so deleting the installer is safe.
static BOOL shortcut(void) {
    wchar_t icon[MAX_PATH], script[MAX_PATH], path[MAX_PATH], old[MAX_PATH];
    if (FAILED(SHGetFolderPathW(NULL,CSIDL_DESKTOPDIRECTORY,NULL,0,path)) ||
        wcslen(path)+32 >= MAX_PATH) return FALSE;
    wcscat_s(path,MAX_PATH,L"\\Nightmare Edition.lnk");
    swprintf(icon,MAX_PATH,L"%ls\\Nightmare-v01.ico",dest);
    swprintf(script,MAX_PATH,L"%ls\\Jogar SOTN Nightmare.bat",dest);
    HRSRC res=FindResourceW(NULL,MAKEINTRESOURCEW(102),RT_RCDATA);
    if (!res) return FALSE;
    const void *bytes=LockResource(LoadResource(NULL,res));
    DWORD size=SizeofResource(NULL,res), written=0;
    if (!bytes || !size) return FALSE;
    HANDLE f=CreateFileW(icon,GENERIC_WRITE,0,NULL,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,NULL);
    if (f!=INVALID_HANDLE_VALUE) {
        BOOL ok=WriteFile(f,bytes,size,&written,NULL) && written==size;
        CloseHandle(f);
        if (!ok) {DeleteFileW(icon);return FALSE;}
    } else if (GetLastError()!=ERROR_FILE_EXISTS) return FALSE;
    IShellLinkW *link=NULL;
    IPersistFile *file=NULL;
    BOOL ok=FALSE;
    if (FAILED(CoCreateInstance(&CLSID_ShellLink,NULL,CLSCTX_INPROC_SERVER,&IID_IShellLinkW,(void**)&link)))
        return FALSE;
    if (FAILED(IShellLinkW_QueryInterface(link,&IID_IPersistFile,(void**)&file))) goto cleanup;
    if (GetFileAttributesW(path)!=INVALID_FILE_ATTRIBUTES) {
        if (FAILED(IPersistFile_Load(file,path,STGM_READ)) ||
            IShellLinkW_GetPath(link,old,MAX_PATH,NULL,SLGP_RAWPATH)!=S_OK ||
            _wcsicmp(old,script)) goto cleanup;
    }
    ok=SUCCEEDED(IShellLinkW_SetPath(link,script)) &&
       SUCCEEDED(IShellLinkW_SetWorkingDirectory(link,dest)) &&
       SUCCEEDED(IShellLinkW_SetDescription(link,L"SOTN Online Nightmare • Beta v0.1 r10")) &&
       SUCCEEDED(IShellLinkW_SetIconLocation(link,icon,0)) &&
       SUCCEEDED(IPersistFile_Save(file,path,TRUE));
    if (ok) SHChangeNotify(SHCNE_UPDATEITEM,SHCNF_PATHW,path,NULL);
cleanup:
    if (file) IPersistFile_Release(file);
    IShellLinkW_Release(link);
    return ok;
}

// Keep the package only for the lifetime of this window. Hash it again on every retry.
static wchar_t cacheDir[MAX_PATH], cached[MAX_PATH];
static void discard_cache(void) {
    if (*cached) DeleteFileW(cached);
    if (*cacheDir) RemoveDirectoryW(cacheDir);
    cached[0]=cacheDir[0]=0;
}

static int download(const wchar_t *path, BOOL reuse) {
    HINTERNET session=NULL, conn=NULL, req=NULL;
    HCRYPTPROV provider=0;
    HCRYPTHASH hash=0;
    HANDLE file=INVALID_HANDLE_VALUE;
    DWORD status=0, length=sizeof(status), count=0, got, written;
    BYTE bytes[65536], digest[32];
    wchar_t hex[65];
    DWORD last=0;
    int result=1;
    if (reuse) {
        result=3;
        file=CreateFileW(path,GENERIC_READ,0,NULL,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,NULL);
    } else {
        session=WinHttpOpen(L"Nightmare/0.1",WINHTTP_ACCESS_TYPE_AUTOMATIC_PROXY,NULL,NULL,0);
        if (!session) goto done;
        WinHttpSetTimeouts(session,15000,15000,30000,60000);
        conn=WinHttpConnect(session,L"@HOST@",443,0);
        if (!conn) goto done;
        req=WinHttpOpenRequest(conn,L"GET",L"@PATH@",NULL,NULL,NULL,WINHTTP_FLAG_SECURE);
        DWORD policy=WINHTTP_OPTION_REDIRECT_POLICY_NEVER;
        if (!req || !WinHttpSetOption(req,WINHTTP_OPTION_REDIRECT_POLICY,&policy,sizeof(policy)) ||
            !WinHttpSendRequest(req,NULL,0,NULL,0,0,0) || !WinHttpReceiveResponse(req,NULL) ||
            !WinHttpQueryHeaders(req,WINHTTP_QUERY_STATUS_CODE|WINHTTP_QUERY_FLAG_NUMBER,NULL,&status,&length,NULL)
            || status!=200) goto done;
        result=2;
        file=CreateFileW(path,GENERIC_WRITE,0,NULL,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,NULL);
    }
    if (file==INVALID_HANDLE_VALUE || !CryptAcquireContextW(&provider,NULL,NULL,PROV_RSA_AES,CRYPT_VERIFYCONTEXT)
        || !CryptCreateHash(provider,CALG_SHA_256,0,0,&hash)) goto done;
    for (;;) {
        if (reuse) {
            if (!ReadFile(file,bytes,sizeof(bytes),&got,NULL)) goto done;
        } else if (!WinHttpReadData(req,bytes,sizeof(bytes),&got)) {result=1; goto done;}
        if (!got) break;
        if (got>TOTAL-count || !CryptHashData(hash,bytes,got,0) ||
            (!reuse && (!WriteFile(file,bytes,got,&written,NULL) || written!=got))) goto done;
        count+=got;
        DWORD progress=(DWORD)((ULONGLONG)count*92/TOTAL);
        if (progress!=last) {
            last=progress;
            PostMessageW(win,UPDATE,progress,0);
        }
    }
    result=3;
    length=sizeof(digest);
    if (count!=TOTAL || !CryptGetHashParam(hash,HP_HASHVAL,digest,&length,0) || length!=32) goto done;
    for (int i=0;i<32;i++) swprintf(hex+2*i,3,L"%02x",digest[i]);
    if (!wcscmp(hex,L"@SHA@")) result=0;
done:
    if (file!=INVALID_HANDLE_VALUE) CloseHandle(file);
    if (hash) CryptDestroyHash(hash);
    if (provider) CryptReleaseContext(provider,0);
    if (req) WinHttpCloseHandle(req);
    if (conn) WinHttpCloseHandle(conn);
    if (session) WinHttpCloseHandle(session);
    return result;
}

static DWORD WINAPI install(void *unused) {
    wchar_t tmp[MAX_PATH],suffix[50],cmd[1024];
    GUID id;
    DWORD result=2;
    BOOL reuse=!!*cached;
    if (!reuse) {
        DWORD n=GetTempPathW(MAX_PATH,tmp);
        if (!n || n+70>=MAX_PATH || CoCreateGuid(&id)!=S_OK || !StringFromGUID2(&id,suffix,50)) goto finish;
        swprintf(cacheDir,MAX_PATH,L"%lsNightmare-%ls",tmp,suffix);
        if (!CreateDirectoryW(cacheDir,NULL)) {cacheDir[0]=0;goto finish;}
        swprintf(cached,MAX_PATH,L"%ls\\setup.exe",cacheDir);
    }
    result=download(cached,reuse);
    if (result) discard_cache();
    if (!result) {
        PostMessageW(win,UPDATE,96,0);
        STARTUPINFOW startup={0};
        PROCESS_INFORMATION child={0};
        startup.cb=sizeof(startup);
        swprintf(cmd,1024,L"\"%ls\" --sem-gui --sim --destino \"%ls\"",cached,dest);
        result=4;
        // Pass the optional backup secret only to setup, never as a command-line argument.
        BOOL set=SetEnvironmentVariableW(L"NIGHTMARE_RESTORE_KEY",restoreKey[0]?restoreKey:NULL);
        BOOL launched=(set || !restoreKey[0]) && CreateProcessW(cached,cmd,NULL,NULL,FALSE,CREATE_NO_WINDOW,NULL,cacheDir,&startup,&child);
        SetEnvironmentVariableW(L"NIGHTMARE_RESTORE_KEY",NULL);
        SecureZeroMemory(restoreKey,sizeof restoreKey);
        if (launched) {
            DWORD code;
            WaitForSingleObject(child.hProcess,INFINITE);
            if (GetExitCodeProcess(child.hProcess,&code) && !code) result=0;
            CloseHandle(child.hProcess);
            CloseHandle(child.hThread);
        }
    }

finish:
    SecureZeroMemory(restoreKey,sizeof restoreKey);
    PostMessageW(win,DONE,result,0);
    return 0;
}

static HWND control(LPCWSTR cls,LPCWSTR text,DWORD style,int x,int y,int w,int h,int id) {
    HWND child=CreateWindowW(cls,text,WS_VISIBLE|WS_CHILD|style,x,y,w,h,win,(HMENU)(INT_PTR)id,NULL,NULL);
    SendMessageW(child,WM_SETFONT,(WPARAM)(id==10?heading:font),TRUE);
    return child;
}
// The installed Python process replaces a small, UTF-8 status file atomically.
// Read only snapshots produced by this run; a previous "ready" is not progress.
static void setup_progress(void) {
    wchar_t path[MAX_PATH],stage[128],msg[260];
    swprintf(path,MAX_PATH,L"%ls\\data\\nightmare-progress.txt",dest);
    HANDLE f=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,
                         NULL,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,NULL);
    if (f==INVALID_HANDLE_VALUE) return;
    FILETIME modified;
    char line[256]={0};
    DWORD n=0;
    BOOL fresh=GetFileTime(f,NULL,NULL,&modified) && CompareFileTime(&modified,&started)>=0;
    if (fresh) ReadFile(f,line,sizeof(line)-1,&n,NULL);
    CloseHandle(f);
    if (!n) return;
    line[strcspn(line,"\r\n")]=0;
    char *end=NULL;
    long percent=strtol(line,&end,10);
    if (end==line || *end!=' ' || percent<1 || percent>100 ||
        !MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,end+1,-1,stage,128)) return;
    DWORD seconds=(DWORD)((GetTickCount64()-setupTime)/1000);
    long overall=20+percent*79/100;
    overallPercent=(DWORD)overall;
    swprintf(msg,260,L"%ld%%  ·  %ls  ·  %02lu:%02lu\r\nLog em data\\nightmare-setup.log",
             overall,stage,seconds/60,seconds%60);
    SetWindowTextW(label,msg);
    SendMessageW(bar,PBM_SETPOS,(WPARAM)overall,0);
}

static LRESULT CALLBACK handle(HWND h,UINT msg,WPARAM w,LPARAM l) {
    if (msg==WM_CLOSE && busy) return 0;
    if (msg==WM_DESTROY) {if (!busy) discard_cache();PostQuitMessage(0);return 0;}
    if (msg==WM_COMMAND && !busy) {
        if (LOWORD(w)==5 && !ready) {
            BOOL local=SendMessageW(localDiscs,BM_GETCHECK,0,0)==BST_CHECKED;
            EnableWindow(keybox,!local);
            SetWindowTextW(keybox,L"");
            SetWindowTextW(label,local?L"Vou procurar os discos de PS1, Saturn e PSP em Downloads, Importar e na instalação."
                                       :L"Digite a chave do backup pessoal para baixar os discos que faltam da VPS.");
            if (!local) SetFocus(keybox);
            return 0;
        }
        if (LOWORD(w)==1 && !ready) {
            BROWSEINFOW info={0};
            info.hwndOwner=h;
            info.lpszTitle=L"Escolha uma pasta vazia ou uma instalação anterior do Nightmare.";
            info.ulFlags=BIF_USENEWUI|BIF_RETURNONLYFSDIRS;
            LPITEMIDLIST pidl=SHBrowseForFolderW(&info);
            wchar_t selected[MAX_PATH];
            if (pidl && SHGetPathFromIDListW(pidl,selected)) SetWindowTextW(folder,selected);
            if (pidl) CoTaskMemFree(pidl);
        } else if (LOWORD(w)==2 && ready) {
            wchar_t game[MAX_PATH];
            swprintf(game,MAX_PATH,L"%ls\\Jogar SOTN Nightmare.bat",dest);
            if ((INT_PTR)ShellExecuteW(h,L"open",game,NULL,dest,SW_SHOWNORMAL)<=32)
                ShellExecuteW(h,L"open",dest,NULL,NULL,SW_SHOWNORMAL);
        } else if (LOWORD(w)==2) {
            int len=GetWindowTextLengthW(folder);
            GetWindowTextW(folder,dest,MAX_PATH);
            if (len<4 || len>200 || dest[1]!=L':' || dest[2]!=L'\\' || wcschr(dest,L'"')) {
                MessageBoxW(h,L"Escolha uma pasta local válida, com até 200 caracteres.",title,MB_ICONWARNING);
                return 0;
            }
            while (len>3 && dest[len-1]==L'\\') dest[--len]=0;
            int n=GetWindowTextLengthW(keybox);
            GetWindowTextW(keybox,restoreKey,33);
            if (!n && SendMessageW(localDiscs,BM_GETCHECK,0,0)!=BST_CHECKED) {
                SetWindowTextW(label,L"Para baixar da VPS, digite sua chave de 32 caracteres. Se já tem os discos, marque a opção de arquivos locais.");
                SetFocus(keybox);
                return 0;
            }
            if (n && (n!=32 || wcsspn(restoreKey,L"0123456789abcdefABCDEF")!=32)) {
                SecureZeroMemory(restoreKey,sizeof restoreKey);
                SetWindowTextW(label,L"A chave do backup deve conter 32 caracteres de 0 a 9 ou de A a F.");
                SetFocus(keybox);
                return 0;
            }
            SetWindowTextW(keybox,L"");
            EnableWindow(keybox,FALSE);EnableWindow(localDiscs,FALSE);
            overallPercent=0;
            EnableWindow(desk,FALSE);busy=TRUE;
            EnableWindow(action,FALSE); EnableWindow(folder,FALSE); EnableWindow(pick,FALSE);
            SetWindowTextW(label,*cached?L"Conferindo o aplicativo já baixado…":L"Baixando o aplicativo de 103 MB…");
            GetSystemTimeAsFileTime(&started);
            SendMessageW(bar,PBM_SETPOS,0,0);
            HANDLE thread=CreateThread(NULL,0,install,NULL,0,NULL);
            if (thread) CloseHandle(thread); else PostMessageW(h,DONE,2,0);
        }
        return 0;
    }
    if (msg==WM_TIMER && w==1 && busy) {
        setup_progress();
        return 0;
    }
    if (msg==UPDATE) {
        if (w==96) {
            SetWindowTextW(label,L"Instalando e preparando o Ultimate 1.5. Pode levar alguns minutos…");
            setupTime=GetTickCount64();overallPercent=20;
            SetTimer(h,1,1000,NULL);
        }
        SendMessageW(bar,PBM_SETPOS,w==96?20:w*19/92,0);
        return 0;
    }
    if (msg==DONE) {
        KillTimer(h,1);
        const wchar_t *notes[]={L"Pronto! Abra Jogar SOTN Nightmare na pasta do jogo.",
            L"Não foi possível baixar. Confira a conexão e tente novamente.",
            L"Verifique o espaço livre e o acesso à pasta temporária.",
            L"Arquivo incompleto ou inválido. Nada foi executado.",
            L"Feche o jogo e escolha uma pasta vazia ou uma instalação do Nightmare."};
        busy=FALSE;
        ready=FALSE;
        SetWindowTextW(label,notes[w<=4?w:4]);
        if (!w) {
            BOOL iconOK=SendMessageW(desk,BM_GETCHECK,0,0)!=BST_CHECKED || shortcut();
            wchar_t report[MAX_PATH];
            swprintf(report,MAX_PATH,L"%ls\\data\\nightmare-setup.txt",dest);
            WIN32_FILE_ATTRIBUTE_DATA info;
            char state[64]={0};
            if (GetFileAttributesExW(report,GetFileExInfoStandard,&info) &&
                CompareFileTime(&info.ftLastWriteTime,&started)>=0) {
                FILE *file=_wfopen(report,L"rb");
                if (file) {
                    if (!fgets(state,sizeof state,file)) state[0]=0;
                    fclose(file);
                }
            }
            state[strcspn(state,"\r\n")]=0;
            ready=!strcmp(state,"ready");
            if (ready)
                SetWindowTextW(label,iconOK?L"Pronto para jogar. Ultimate 1.5 verificado e Nightmare Edition ativa."
                                           :L"Pronto para jogar. Atalho indisponível. Clique em Jogar agora.");
            else if (!strncmp(state,"missing ",8)) {
                wchar_t msg[192];
                swprintf(msg,192,L"Faltam%ls%ls%ls. Adicione os discos em Downloads ou desmarque arquivos locais e digite sua chave.",
                    strstr(state,"PS1") ? L" PS1" : L"", strstr(state,"Saturn") ? L" Saturn" : L"",
                    strstr(state,"PSP") ? L" PSP" : L"");
                SetWindowTextW(label,msg);
            } else if (!strcmp(state,"key"))
                SetWindowTextW(label,L"Backup não encontrado. Confira a chave de restauração e tente novamente.");
            else if (!strcmp(state,"download"))
                SetWindowTextW(label,L"Falha no download ou na validação do backup. Confira sua conexão e digite a chave novamente.");
            else if (!strcmp(state,"space"))
                SetWindowTextW(label,L"Falta espaço para o Ultimate. Libere 5 GB e tente novamente.");
            else
                SetWindowTextW(label,L"Ultimate pendente. Confira data\\nightmare-setup.log e tente novamente.");
        }
        if (ready) discard_cache();
        EnableWindow(localDiscs,!ready);
        EnableWindow(keybox,!ready && SendMessageW(localDiscs,BM_GETCHECK,0,0)!=BST_CHECKED);
        EnableWindow(desk,!ready);
        EnableWindow(folder,!ready);EnableWindow(pick,!ready);EnableWindow(action,TRUE);
        SendMessageW(bar,PBM_SETPOS,ready?100:overallPercent,0);
        SetWindowTextW(action,ready?L"Jogar agora":L"Tentar novamente");
        return 0;
    }
    return DefWindowProcW(h,msg,w,l);
}
int WINAPI wWinMain(HINSTANCE instance,HINSTANCE prev,LPWSTR args,int show) {
    CoInitializeEx(NULL,COINIT_APARTMENTTHREADED);
    InitCommonControls();
    WNDCLASSW wc={0};
    wc.lpfnWndProc=handle;wc.hInstance=instance;wc.lpszClassName=L"SotnNetSetup";
    wc.hIcon=LoadIconW(instance,MAKEINTRESOURCEW(101));
    wc.hbrBackground=(HBRUSH)(COLOR_BTNFACE+1);wc.hCursor=LoadCursor(NULL,IDC_ARROW);
    if (!RegisterClassW(&wc)) return 1;
    win=CreateWindowW(wc.lpszClassName,title,WS_CAPTION|WS_SYSMENU|WS_MINIMIZEBOX,
        (GetSystemMetrics(SM_CXSCREEN)-570)/2,(GetSystemMetrics(SM_CYSCREEN)-445)/2,
        570,445,NULL,NULL,instance,NULL);
    if (!win) return 1;
    font=CreateFontW(-16,0,0,0,400,0,0,0,1,0,0,5,0,L"Segoe UI");
    heading=CreateFontW(-30,0,0,0,600,0,0,0,1,0,0,5,0,L"Georgia");
    if (SUCCEEDED(SHGetFolderPathW(NULL,CSIDL_LOCAL_APPDATA,NULL,0,dest)))
        wcscat_s(dest,MAX_PATH,L"\\SOTN-Nightmare");
    control(L"STATIC",L"Nightmare Edition",0,22,16,490,40,10);
    control(L"STATIC",L"Beta v0.1 r10   •   Windows x64   •   Aplicativo de 103 MB",0,24,62,510,25,0);
    control(L"STATIC",L"Pasta de instalação",0,24,101,470,22,0);
    folder=control(L"EDIT",dest,WS_BORDER|WS_TABSTOP|ES_AUTOHSCROLL,24,128,392,27,0);
    pick=control(L"BUTTON",L"Alterar…",WS_TABSTOP,426,126,102,30,1);
    control(L"STATIC",L"Baixar da VPS  •  Chave do backup pessoal (32 caracteres)",0,24,166,510,23,0);
    keybox=control(L"EDIT",L"",WS_BORDER|WS_TABSTOP|ES_PASSWORD|ES_AUTOHSCROLL,24,191,504,26,4);
    localDiscs=control(L"BUTTON",L"Usar arquivos locais em vez de baixar os discos da VPS",WS_TABSTOP|BS_AUTOCHECKBOX,24,222,505,28,5);
    control(L"STATIC",L"Backup de PS1, Saturn e PSP de até 2,13 GB. Reserve 5 GB.",0,24,253,505,24,0);
    bar=control(PROGRESS_CLASSW,NULL,0,24,282,504,16,0);
    label=control(L"STATIC",L"Digite sua chave para restaurar o backup ou marque a opção de arquivos locais.",0,24,306,510,48,0);
    desk=control(L"BUTTON",L"Criar atalho na área de trabalho",WS_TABSTOP|BS_AUTOCHECKBOX,24,354,314,30,3);
    SendMessageW(desk,BM_SETCHECK,BST_CHECKED,0);
    action=control(L"BUTTON",L"Baixar e instalar",WS_TABSTOP|BS_DEFPUSHBUTTON,350,353,178,34,2);
    ShowWindow(win,show);
    MSG m;
    while (GetMessageW(&m,NULL,0,0)>0) {
        if (!IsDialogMessageW(win,&m)) {TranslateMessage(&m);DispatchMessageW(&m);}
    }
    CoUninitialize();
    return 0;
}
