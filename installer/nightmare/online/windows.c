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
static const wchar_t title[]=L"Nightmare Edition  /  Beta v0.1 r15.1";
static HWND importBtn, logBtn, desk, win, folder, pick, action, bar, label, percentage;
static wchar_t dest[MAX_PATH];
static BOOL busy, ready;
static wchar_t lastInstall[MAX_PATH];
static DWORD overallPercent;
static FILETIME started;
static ULONGLONG setupTime;
static HFONT font;

@WINDOWS_DISCS@
static Scan current;
static BOOL autoMode;
static const wchar_t *slotKeys[SLOTS]={L"NIGHTMARE_INPUT_PS1",L"NIGHTMARE_INPUT_SATURN",L"NIGHTMARE_INPUT_PSP"};

// Store the icon with the installed game, so deleting the installer is safe.
static BOOL shortcut(void) {
    wchar_t icon[MAX_PATH], script[MAX_PATH], path[MAX_PATH], old[MAX_PATH];
    if (FAILED(SHGetFolderPathW(NULL,CSIDL_DESKTOPDIRECTORY,NULL,0,path)) ||
        wcslen(path)+32 >= MAX_PATH) return FALSE;
    size_t desktop=wcslen(path);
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
    const wchar_t *names[]={L"\\Nightmare Edition.lnk",L"\\Nightmare Edition r15.1.lnk"};
    for (int i=0;i<2;i++) {
        path[desktop]=0;
        wcscat_s(path,MAX_PATH,names[i]);
        if (GetFileAttributesW(path)==INVALID_FILE_ATTRIBUTES) break;
        if (SUCCEEDED(IPersistFile_Load(file,path,STGM_READ)) &&
            IShellLinkW_GetPath(link,old,MAX_PATH,NULL,SLGP_RAWPATH)==S_OK &&
            !_wcsicmp(old,script)) break;
        if (i==1) goto cleanup;
        // Never reuse arguments or metadata from a different installation's shortcut.
        IPersistFile_Release(file);
        file=NULL;
        IShellLinkW_Release(link);
        link=NULL;
        if (FAILED(CoCreateInstance(&CLSID_ShellLink,NULL,CLSCTX_INPROC_SERVER,&IID_IShellLinkW,(void**)&link)))
            return FALSE;
        if (FAILED(IShellLinkW_QueryInterface(link,&IID_IPersistFile,(void**)&file))) goto cleanup;
    }
    ok=SUCCEEDED(IShellLinkW_SetPath(link,script)) &&
       SUCCEEDED(IShellLinkW_SetWorkingDirectory(link,dest)) &&
       SUCCEEDED(IShellLinkW_SetDescription(link,L"SOTN Online Nightmare • Beta v0.1 r15.1")) &&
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
            PostMessageW(win,UPDATE,progress,reuse?-1:(LPARAM)count);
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
        BOOL env=SetEnvironmentVariableW(L"NIGHTMARE_SOURCE",autoMode?L"automatic":L"manual");
        SetEnvironmentVariableW(L"NIGHTMARE_RESTORE_KEY",NULL);
        for (int i=0;i<SLOTS;i++) {
            const wchar_t *source=current.selected[i];
            if (*source) env=SetEnvironmentVariableW(slotKeys[i],source) && env;
            else SetEnvironmentVariableW(slotKeys[i],NULL);
        }
        BOOL launched=env && CreateProcessW(cached,cmd,NULL,NULL,FALSE,CREATE_NO_WINDOW,NULL,cacheDir,&startup,&child);
        SetEnvironmentVariableW(L"NIGHTMARE_SOURCE",NULL);
        for (int i=0;i<SLOTS;i++) SetEnvironmentVariableW(slotKeys[i],NULL);
        if (launched) {
            DWORD code;
            WaitForSingleObject(child.hProcess,INFINITE);
            if (GetExitCodeProcess(child.hProcess,&code) && !code) result=0;
            CloseHandle(child.hProcess);
            CloseHandle(child.hThread);
        }
    }

finish:
    PostMessageW(win,DONE,result,0);
    return 0;
}

static LRESULT CALLBACK paint_control(HWND,UINT,WPARAM,LPARAM,UINT_PTR,DWORD_PTR);

static HWND control(LPCWSTR cls,LPCWSTR text,DWORD style,int x,int y,int w,int h,int id) {
    HWND child=CreateWindowW(cls,text,WS_VISIBLE|WS_CHILD|style,x,y,w,h,win,(HMENU)(INT_PTR)id,NULL,NULL);
    SendMessageW(child,WM_SETFONT,(WPARAM)font,TRUE);
    if (!wcscmp(cls,L"BUTTON") || id==16) SetWindowSubclass(child,paint_control,1,0);
    return child;
}
static void set_progress(DWORD value) {
    wchar_t text[12];
    overallPercent=value;
    swprintf(text,12,L"%lu%%",(unsigned long)value);
    SetWindowTextW(percentage,text);
    SendMessageW(bar,PBM_SETPOS,value,0);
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
    long overall=6+percent*93/100;
    set_progress((DWORD)overall);
    if (!IsWindowEnabled(logBtn)) {
        wcscpy_s(lastInstall,MAX_PATH,dest);
        EnableWindow(logBtn,TRUE);
    }
    swprintf(msg,260,L"%ls\r\n\r\nTempo de preparação     %02lu:%02lu",stage,seconds/60,seconds%60);
    SetWindowTextW(label,msg);
}

enum { LOCATION, DISCS, INSTALLING };
static int page;
static HWND startGroup[6], discGroup[17], links[SLOTS], states[SLOTS];
static HWND section, hint, back, check, autoButton, manualButton, summary;
static HFONT smallBold;
static HBRUSH paper;
static wchar_t downloads[MAX_PATH], drops[MAX_DROPS][MAX_PATH];
static unsigned revision, dropIndex;
static BOOL scanning, refreshPending, approved;


@WINDOWS_THEME@

static void visible(HWND *group,size_t count,BOOL show) {
    for (size_t i=0;i<count;i++) if (group[i]) ShowWindow(group[i],show?SW_SHOW:SW_HIDE);
}

static BOOL use_auto(void) {
    return SendMessageW(autoButton,BM_GETCHECK,0,0)==BST_CHECKED;
}

static void review(void) {
    BOOL automatic=use_auto();
    SetWindowTextW(hint,automatic?
        L"O Google Drive é a primeira opção. Se falhar, a VPS continua o download.":
        L"Salve os arquivos em Downloads ou arraste-os para esta janela.");
    int count=0;
    BOOL wrong=FALSE;
    for (int i=0;i<SLOTS;i++) {
        State state=current.status[i];
        const wchar_t *s=state==VERIFIED?L"Validado":state==INCORRECT?L"Arquivo incorreto":
                         state==READING?L"Em uso — aguarde":automatic?L"Será baixado":L"Aguardando";
        SetWindowTextW(states[i],s);
        EnableWindow(links[i],state!=VERIFIED);
        if (state==VERIFIED) count++;
        if (state==INCORRECT) wrong=TRUE;
    }
    approved=(count==SLOTS);
    SetWindowTextW(summary,approved?L"3 de 3 validados. Clique em Instalar para preparar o Ultimate 1.5.":
        automatic?L"Arquivos válidos serão reutilizados. Os links abrem o Drive no navegador.":
        wrong?L"Arquivo incorreto ou incompleto. Baixe outra cópia do disco indicado.":
        current.rejected?L"Arquivo não reconhecido. Arraste os arquivos .bin e .iso originais.":
        L"Quando os três arquivos estiverem validados, clique em Instalar.");
    SetWindowTextW(action,automatic&&!approved?L"Baixar e instalar":L"Instalar");
    EnableWindow(action,approved||automatic);
}

static void scan(BOOL force) {
    if (page!=DISCS) return;
    if (scanning) {refreshPending|=force;return;}
    Scan *s=calloc(1,sizeof(*s));
    if (!s) return;
    s->target=win;s->revision=revision;s->refresh=force;
    wcscpy_s(s->root,MAX_PATH,dest);
    wcscpy_s(s->downloads,MAX_PATH,downloads);
    memcpy(s->drops,drops,sizeof(drops));
    HANDLE worker=CreateThread(NULL,0,scan_files,s,0,NULL);
    if (!worker) {free(s);SetWindowTextW(summary,L"Falha na leitura. Clique em Verificar arquivos.");return;}
    CloseHandle(worker);
    scanning=TRUE;
    if (force) {
        SetWindowTextW(summary,L"Conferindo tamanho e SHA-256 dos discos…");
        if (!use_auto()) EnableWindow(action,FALSE);
    }
}

static void show_page(int next) {
    page=next;
    revision++;
    KillTimer(win,2);
    DragAcceptFiles(win,page==DISCS);
    visible(startGroup,ARRAYSIZE(startGroup),page==LOCATION);
    visible(discGroup,ARRAYSIZE(discGroup),page==DISCS);
    ShowWindow(bar,page==INSTALLING?SW_SHOW:SW_HIDE);
    ShowWindow(percentage,page==INSTALLING?SW_SHOW:SW_HIDE);
    ShowWindow(label,page==INSTALLING?SW_SHOW:SW_HIDE);
    ShowWindow(logBtn,page==INSTALLING?SW_SHOW:SW_HIDE);
    ShowWindow(back,page==LOCATION?SW_HIDE:SW_SHOW);
    EnableWindow(back,page==DISCS);
    EnableWindow(action,TRUE);
    MoveWindow(hint,LEFT,page==DISCS?165:116,RIGHT-LEFT,46,TRUE);
    InvalidateRect(win,NULL,FALSE);
    if (page==LOCATION) {
        SetWindowTextW(section,L"Onde instalar?");
        SetWindowTextW(hint,L"Escolha uma pasta vazia para começar ou selecione a pasta do Nightmare para atualizar e manter seus saves.");
        SetWindowTextW(action,L"Avançar");
        SetFocus(action);
    } else if (page==DISCS) {
        SetWindowTextW(section,L"Como deseja instalar?");
        ZeroMemory(&current,sizeof(current));
        review();
        scan(TRUE);SetTimer(win,2,3000,NULL);
        SetFocus(use_auto()?autoButton:manualButton);
    } else {
        SetWindowTextW(section,L"Preparando o jogo");
        SetWindowTextW(hint,L"A montagem do Ultimate 1.5 pode levar alguns minutos. A Nightmare Edition será ativada nos novos castelos.");
        EnableWindow(action,FALSE);EnableWindow(logBtn,FALSE);
        SetWindowTextW(action,L"Instalando…");
    }
}

static void open_import(void) {
    wchar_t path[MAX_PATH];
    swprintf(path,MAX_PATH,L"%ls\\Importar",dest);
    int result=SHCreateDirectoryExW(win,path,NULL);
    DWORD attr=GetFileAttributesW(path);
    if ((result!=ERROR_SUCCESS && result!=ERROR_ALREADY_EXISTS) ||
        attr==INVALID_FILE_ATTRIBUTES || !(attr&FILE_ATTRIBUTE_DIRECTORY) ||
        (attr&FILE_ATTRIBUTE_REPARSE_POINT) ||
        (INT_PTR)ShellExecuteW(win,L"open",path,NULL,NULL,SW_SHOWNORMAL)<=32)
        SetWindowTextW(summary,L"Não consegui abrir Importar. Use Downloads ou volte e escolha outra pasta.");
}

static void handle_drop(HDROP h) {
    UINT n=DragQueryFileW(h,0xffffffff,NULL,0);
    for (UINT i=0;i<n && i<MAX_DROPS;i++) {
        if (DragQueryFileW(h,i,NULL,0)>=MAX_PATH) {
            SetWindowTextW(summary,L"Caminho muito longo. Copie o arquivo para Importar.");
            continue;
        }
        DragQueryFileW(h,i,drops[dropIndex++%MAX_DROPS],MAX_PATH);
    }
    DragFinish(h);
    revision++;
    scan(TRUE);
}

static BOOL choose_dest(void) {
    int len=GetWindowTextLengthW(folder);
    GetWindowTextW(folder,dest,MAX_PATH);
    if (len<4 || len>200 || dest[1]!=L':' || dest[2]!=L'\\' || wcschr(dest,L'"')) {
        MessageBoxW(win,L"Escolha uma pasta local válida, com até 200 caracteres.",title,MB_ICONWARNING);
        return FALSE;
    }
    while (len>3 && dest[len-1]==L'\\') dest[--len]=0;
    return len>3;
}

static void start_setup(void) {
    autoMode=use_auto();
    if (!autoMode && !approved) return;
    busy=TRUE;
    show_page(INSTALLING);
    SetWindowTextW(label,*cached?L"Conferindo o aplicativo já baixado…":L"Baixando o aplicativo de 103 MB…");
    GetSystemTimeAsFileTime(&started);
    set_progress(0);
    HANDLE thread=CreateThread(NULL,0,install,NULL,0,NULL);
    if (thread) CloseHandle(thread); else PostMessageW(win,DONE,2,0);
}

static LRESULT CALLBACK handle(HWND h,UINT msg,WPARAM w,LPARAM l) {
    if (msg==WM_CLOSE && busy) return 0;
    if (msg==WM_DESTROY) {if (!busy) discard_cache();PostQuitMessage(0);return 0;}
    if (msg==WM_DROPFILES) {
        if (page==DISCS) handle_drop((HDROP)w);else DragFinish((HDROP)w);
        return 0;
    }
    if (msg==WM_ERASEBKGND) return 1;
    if (msg==WM_PAINT || msg==WM_PRINTCLIENT) {
        PAINTSTRUCT ps;
        HDC dc=msg==WM_PAINT?BeginPaint(h,&ps):(HDC)w;
        scene(dc);
        if (msg==WM_PAINT) EndPaint(h,&ps);
        return 0;
    }
    if (msg==WM_COMMAND && (HWND)l==folder && (HIWORD(w)==EN_SETFOCUS||HIWORD(w)==EN_KILLFOCUS)) {
        RECT border={LEFT,211,RIGHT-122,253};
        InvalidateRect(h,&border,FALSE);
    }
    if (msg==WM_CTLCOLORSTATIC || msg==WM_CTLCOLOREDIT) {
        HWND item=(HWND)l;
        HDC dc=(HDC)w;
        COLORREF color=item==hint || item==summary || GetDlgCtrlID(item)==18?MUTED:IVORY;
        if (item==section && ready) color=JADE;
        if (item==percentage) color=ready?JADE:GOLD;
        if (item==summary && approved) color=JADE;
        if (item==label && !busy) color=ready?JADE:ROSE;
        for (int i=0;i<SLOTS;i++) if (item==states[i])
            color=current.status[i]==VERIFIED?JADE:current.status[i]==INCORRECT?ROSE:MUTED;
        SetTextColor(dc,color);
        SetBkColor(dc,item==folder?PANEL:NIGHT);
        return (LRESULT)(item==folder?field:paper);
    }
    if (msg==WM_TIMER && w==2) {scan(FALSE);return 0;}
    if (msg==SCANNED) {
        Scan *s=(Scan*)l;
        scanning=FALSE;
        if (page==DISCS && revision==s->revision) {current=*s;review();}
        free(s);
        if (refreshPending) {refreshPending=FALSE;scan(TRUE);}
        return 0;
    }
    if (msg==WM_COMMAND && (!busy || LOWORD(w)==5) && l && HIWORD(w)==BN_CLICKED) {
        int id=LOWORD(w);
        if (id==5 && *lastInstall) {
            wchar_t path[MAX_PATH];
            swprintf(path,MAX_PATH,L"%ls\\data\\nightmare-setup.log",lastInstall);
            if ((INT_PTR)ShellExecuteW(h,L"open",path,NULL,lastInstall,SW_SHOWNORMAL)<=32)
                SetWindowTextW(label,L"Não consegui abrir o registro da instalação.");
        } else if (id==1 && page==LOCATION) {
            BROWSEINFOW info={0};
            info.hwndOwner=h;
            info.lpszTitle=L"Escolha uma pasta vazia ou uma instalação anterior do Nightmare.";
            info.ulFlags=BIF_USENEWUI|BIF_RETURNONLYFSDIRS;
            LPITEMIDLIST pidl=SHBrowseForFolderW(&info);
            wchar_t selected[MAX_PATH];
            if (pidl && SHGetPathFromIDListW(pidl,selected)) SetWindowTextW(folder,selected);
            if (pidl) CoTaskMemFree(pidl);
        } else if (id==6 && !ready) {
            show_page(page==DISCS?LOCATION:DISCS);
        } else if (id==2 && ready) {
            wchar_t game[MAX_PATH];
            swprintf(game,MAX_PATH,L"%ls\\Jogar SOTN Nightmare.bat",dest);
            if ((INT_PTR)ShellExecuteW(h,L"open",game,NULL,dest,SW_SHOWNORMAL)<=32)
                ShellExecuteW(h,L"open",dest,NULL,NULL,SW_SHOWNORMAL);
        } else if (id==2 && page==LOCATION) {
            if (choose_dest()) show_page(DISCS);
        } else if (page==DISCS) {
            if (id>=20 && id<20+SLOTS) {
                if ((INT_PTR)ShellExecuteW(win,L"open",discs[id-20].link,NULL,NULL,SW_SHOWNORMAL)<=32)
                    SetWindowTextW(summary,L"Não consegui abrir o navegador. Confira o navegador padrão ou use a instalação automática.");
            } else if (id==4) open_import();
            else if (id==7) {revision++;scan(TRUE);}
            else if (id==8 || id==17) review();
            else if (id==2) start_setup();
        } else if (id==2 && page==INSTALLING) start_setup();
        return 0;
    }
    if (msg==WM_TIMER && w==1 && busy) {
        setup_progress();
        return 0;
    }
    if (msg==UPDATE) {
        if (w==96) {
            SetWindowTextW(label,L"Conferindo a instalação e preparando os downloads…");
            setupTime=GetTickCount64();
            SetTimer(h,1,1000,NULL);
        } else if (l>0) {
            wchar_t message[100];
            swprintf(message,100,L"Baixando o aplicativo     %lu de %lu MB",
                     ((unsigned long)l+500000)/1000000,((unsigned long)TOTAL+500000)/1000000);
            SetWindowTextW(label,message);
        }
        set_progress(w==96?6:(DWORD)w*5/92);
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
            wcscpy_s(lastInstall,MAX_PATH,dest);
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
            if (ready) {
                BOOL iconOK=SendMessageW(desk,BM_GETCHECK,0,0)!=BST_CHECKED || shortcut();
                SetWindowTextW(label,iconOK?L"Pronto para jogar. Ultimate 1.5 verificado e Nightmare Edition ativa."
                                           :L"Pronto para jogar. Atalho indisponível. Clique em Jogar agora.");
            } else if (!strncmp(state,"download ",9)) {
                wchar_t msg[192];
                swprintf(msg,192,L"Download de %ls interrompido. Clique em Retomar instalação ou em Voltar para baixar manualmente.",
                    !strcmp(state+9,"PS1")?L"PS1":!strcmp(state+9,"Saturn")?L"Saturn":L"PSP");
                SetWindowTextW(label,msg);
            } else if (!strncmp(state,"missing ",8)) {
                wchar_t msg[192];
                swprintf(msg,192,L"Aplicativo instalado. Faltam%ls%ls%ls. Clique em Voltar e confira os arquivos indicados.",
                    strstr(state,"PS1") ? L" PS1" : L"", strstr(state,"Saturn") ? L" Saturn" : L"",
                    strstr(state,"PSP") ? L" PSP" : L"");
                SetWindowTextW(label,msg);
            } else if (!strcmp(state,"space"))
                SetWindowTextW(label,L"Falta espaço para o Ultimate. Libere 6 GB e tente novamente.");
            else
                SetWindowTextW(label,L"Ultimate pendente. Confira data\\nightmare-setup.log e tente novamente.");
        }
        if (ready) discard_cache();
        EnableWindow(back,!ready);
        if (ready) {
            SetWindowTextW(section,L"Instalação concluída");
            SetWindowTextW(hint,L"Tudo pronto. Clique em Jogar agora para abrir o Nightmare.");
        }
        if (!ready) {
            SetWindowTextW(section,L"Instalação pendente");
            SetWindowTextW(hint,L"Confira a mensagem abaixo. Para mudar o método de instalação ou a pasta de destino, clique em Voltar.");
        }
        EnableWindow(logBtn,!w);
        InvalidateRect(win,NULL,FALSE);
        InvalidateRect(label,NULL,FALSE);
        EnableWindow(desk,!ready);
        EnableWindow(folder,!ready);EnableWindow(pick,!ready);EnableWindow(action,TRUE);
        set_progress(ready?100:overallPercent);
        SetWindowTextW(action,ready?L"Jogar agora":w?L"Tentar novamente":L"Retomar instalação");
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
    paper=CreateSolidBrush(NIGHT);
    field=CreateSolidBrush(PANEL);
    castle=load_castle(instance);
    wc.hbrBackground=paper;wc.hCursor=LoadCursor(NULL,IDC_ARROW);
    if (!RegisterClassW(&wc)) return 1;
    RECT box={0,0,WIDTH,HEIGHT};
    DWORD style=WS_CLIPCHILDREN|WS_CAPTION|WS_SYSMENU|WS_MINIMIZEBOX;
    AdjustWindowRect(&box,style,FALSE);
    int width=box.right-box.left,height=box.bottom-box.top;
    win=CreateWindowW(wc.lpszClassName,title,style,(GetSystemMetrics(SM_CXSCREEN)-width)/2,
        (GetSystemMetrics(SM_CYSCREEN)-height)/2,width,height,NULL,NULL,instance,NULL);
    if (!win) return 1;
    BOOL dark=TRUE;
    DwmSetWindowAttribute(win,20,&dark,sizeof(dark));
    font=face(16,400,L"Segoe UI");
    caption=face(14,600,L"Segoe UI");
    smallBold=face(16,600,L"Segoe UI");
    display=face(31,400,L"Georgia");
    brand=face(47,400,L"Georgia");
    if (SUCCEEDED(SHGetFolderPathW(NULL,CSIDL_LOCAL_APPDATA,NULL,0,dest)))
        wcscat_s(dest,MAX_PATH,L"\\SOTN-Nightmare");
    PWSTR known=NULL;
    if (SUCCEEDED(SHGetKnownFolderPath(&FOLDERID_Downloads,0,NULL,&known))) {
        if (wcslen(known)<MAX_PATH) wcscpy_s(downloads,MAX_PATH,known);
        CoTaskMemFree(known);
    }
    section=control(L"STATIC",L"",0,LEFT,62,528,43,12);
    SendMessageW(section,WM_SETFONT,(WPARAM)display,TRUE);
    hint=control(L"STATIC",L"",0,LEFT,116,528,46,13);
    startGroup[0]=control(L"STATIC",L"Pasta de instalação",0,LEFT,181,528,23,0);
    SendMessageW(startGroup[0],WM_SETFONT,(WPARAM)smallBold,TRUE);
    startGroup[1]=folder=control(L"EDIT",dest,WS_TABSTOP|ES_AUTOHSCROLL,LEFT+10,222,386,23,9);
    startGroup[2]=pick=control(L"BUTTON",L"Alterar…",WS_TABSTOP,742,211,110,42,1);
    startGroup[3]=desk=control(L"BUTTON",L"Criar atalho na área de trabalho",WS_TABSTOP|BS_AUTOCHECKBOX,LEFT,266,388,34,3);
    SendMessageW(desk,BM_SETCHECK,BST_CHECKED,0);
    startGroup[4]=control(L"STATIC",L"Espaço necessário",0,LEFT,353,528,25,0);
    SendMessageW(startGroup[4],WM_SETFONT,(WPARAM)smallBold,TRUE);
    startGroup[5]=control(L"STATIC",L"Reserve 6 GB para instalar o jogo. Se preferir baixar os discos pelo navegador, reserve mais 2,14 GB na pasta de downloads.",0,LEFT,388,528,80,18);
    discGroup[14]=autoButton=control(L"BUTTON",L"Instalação automática",WS_GROUP|WS_TABSTOP|BS_AUTORADIOBUTTON,LEFT,109,260,42,8);
    discGroup[16]=manualButton=control(L"BUTTON",L"Instalação manual",BS_AUTORADIOBUTTON,592,109,260,42,17);
    SendMessageW(autoButton,BM_SETCHECK,BST_CHECKED,0);
    for (int i=0;i<SLOTS;i++) {
        int y=221+i*53;
        wchar_t file[96];
        swprintf(file,96,L"%ls   ·   %lu MB",discs[i].file,(unsigned long)((discs[i].size+500000)/1000000));
        HWND platform=control(L"STATIC",discs[i].title,i==0?WS_GROUP:0,LEFT,y,212,21,0);
        SendMessageW(platform,WM_SETFONT,(WPARAM)smallBold,TRUE);
        discGroup[i*4]=platform;
        discGroup[i*4+1]=control(L"STATIC",file,0,LEFT,y+21,212,20,18);
        SendMessageW(discGroup[i*4+1],WM_SETFONT,(WPARAM)caption,TRUE);
        discGroup[i*4+2]=states[i]=control(L"STATIC",L"",SS_CENTERIMAGE,547,y+2,146,36,30+i);
        discGroup[i*4+3]=links[i]=control(L"BUTTON",L"Baixar no Drive",WS_TABSTOP,697,y+2,155,36,20+i);
    }
    discGroup[12]=importBtn=control(L"BUTTON",L"Abrir pasta Importar",WS_TABSTOP,LEFT,389,197,35,4);
    discGroup[13]=check=control(L"BUTTON",L"Verificar arquivos",WS_TABSTOP,533,389,177,35,7);
    discGroup[15]=summary=control(L"STATIC",L"",0,LEFT,438,528,47,14);
    percentage=control(L"STATIC",L"0%",SS_RIGHT,RIGHT-99,177,99,42,19);
    SendMessageW(percentage,WM_SETFONT,(WPARAM)display,TRUE);
    bar=control(PROGRESS_CLASSW,NULL,PBS_SMOOTH,LEFT,227,528,12,16);
    label=control(L"STATIC",L"",0,LEFT,261,528,105,15);
    SendMessageW(label,WM_SETFONT,(WPARAM)smallBold,TRUE);
    logBtn=control(L"BUTTON",L"Ver registro",WS_TABSTOP|WS_DISABLED,LEFT,388,157,36,5);
    back=control(L"BUTTON",L"Voltar",WS_TABSTOP,LEFT,508,114,42,6);
    action=control(L"BUTTON",L"Avançar",WS_TABSTOP|BS_DEFPUSHBUTTON,636,508,216,42,2);
    show_page(LOCATION);
    ShowWindow(win,show);
    MSG m;
    while (GetMessageW(&m,NULL,0,0)>0) {
        if (m.message==WM_KEYDOWN && m.wParam==VK_RETURN &&
            GetFocus()!=autoButton && GetFocus()!=manualButton && GetFocus()!=check && GetFocus()!=back && GetFocus()!=importBtn &&
            GetFocus()!=pick && GetFocus()!=logBtn && GetFocus()!=links[0] && GetFocus()!=links[1] &&
            GetFocus()!=links[2] && IsWindowEnabled(action)) {
            SendMessageW(action,BM_CLICK,0,0);
            continue;
        }
        if (!IsDialogMessageW(win,&m)) {TranslateMessage(&m);DispatchMessageW(&m);}
    }
    DeleteObject(font);DeleteObject(caption);DeleteObject(smallBold);
    DeleteObject(display);DeleteObject(brand);
    DeleteObject(paper);DeleteObject(field);
    if (castle) DeleteObject(castle);
    CoUninitialize();
    return 0;
}
