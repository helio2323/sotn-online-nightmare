// The wizard scans read-only. The installer verifies the chosen files again on copy.
#define SCANNED (WM_APP+3)
#define SLOTS 3
#define MAX_DROPS 16
typedef struct {
    const wchar_t *title, *file, *sha, *link;
    DWORD size;
} Disc;
static const Disc discs[SLOTS]={
@DRIVE_DISCS@
};

typedef enum {ABSENT, INCORRECT, READING, VERIFIED} State;
typedef struct {
    HWND target;
    unsigned revision;
    BOOL refresh, rejected;
    wchar_t root[MAX_PATH], downloads[MAX_PATH], drops[MAX_DROPS][MAX_PATH];
    State status[SLOTS];
    wchar_t selected[SLOTS][MAX_PATH];
} Scan;
typedef struct {
    wchar_t path[MAX_PATH];
    FILETIME modified;
    DWORD size;
    State result;
} Checked;

// Only touched by the one scanner thread. The cache is a UI optimization, never
// an authorization to install. A manual recheck also drops the cache.
static Checked checked[48];
static unsigned nextChecked;
static State verify_file(const wchar_t *path, int i, const WIN32_FILE_ATTRIBUTE_DATA *stat) {
    for (int n=0;n<48;n++) {
        Checked *known=&checked[n];
        if (known->size==stat->nFileSizeLow && !wcscmp(known->path,path) &&
            !CompareFileTime(&known->modified,&stat->ftLastWriteTime))
            return known->result;
    }
    HANDLE file=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,
                            FILE_FLAG_SEQUENTIAL_SCAN|FILE_FLAG_OPEN_REPARSE_POINT,NULL);
    if (file==INVALID_HANDLE_VALUE) return READING;
    HCRYPTPROV provider=0;
    HCRYPTHASH hash=0;
    State result=READING;
    BYTE bytes[65536], digest[32];
    DWORD got, length=sizeof(digest), total=0;
    if (!CryptAcquireContextW(&provider,NULL,NULL,PROV_RSA_AES,CRYPT_VERIFYCONTEXT) ||
        !CryptCreateHash(provider,CALG_SHA_256,0,0,&hash)) goto end;
    for (;;) {
        if (!ReadFile(file,bytes,sizeof(bytes),&got,NULL)) goto end;
        if (!got) break;
        if (got>discs[i].size-total || !CryptHashData(hash,bytes,got,0)) goto end;
        total+=got;
    }
    if (total!=discs[i].size || !CryptGetHashParam(hash,HP_HASHVAL,digest,&length,0) ||
        length!=32) goto end;
    wchar_t hex[65];
    for (int j=0;j<32;j++) swprintf(hex+2*j,3,L"%02x",digest[j]);
    result=wcscmp(hex,discs[i].sha) ? INCORRECT : VERIFIED;
    Checked *entry=&checked[nextChecked++%48];
    wcscpy_s(entry->path,MAX_PATH,path);
    entry->size=total;entry->modified=stat->ftLastWriteTime;entry->result=result;
end:
    if (hash) CryptDestroyHash(hash);
    if (provider) CryptReleaseContext(provider,0);
    CloseHandle(file);
    return result;
}

static void consider(Scan *s,const wchar_t *path,BOOL explicitDrop) {
    WIN32_FILE_ATTRIBUTE_DATA st;
    const wchar_t *name=wcsrchr(path,L'\\');
    name=name?name+1:path;
    const wchar_t *ext=wcsrchr(name,L'.');
    if (!ext || (_wcsicmp(ext,L".bin") && _wcsicmp(ext,L".iso")) ||
        !GetFileAttributesExW(path,GetFileExInfoStandard,&st) ||
        (st.dwFileAttributes&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT))) {
        if (explicitDrop) s->rejected=TRUE;
        return;
    }
    for (int i=0;i<SLOTS;i++) {
        const wchar_t *expected=wcsrchr(discs[i].file,L'.');
        if (!st.nFileSizeHigh && st.nFileSizeLow==discs[i].size && !_wcsicmp(ext,expected)) {
            if (s->status[i]==VERIFIED) return;
            State state=verify_file(path,i,&st);
            if (state>s->status[i]) s->status[i]=state;
            if (state==VERIFIED) wcscpy_s(s->selected[i],MAX_PATH,path);
            return;
        }
    }
    for (int i=0;i<SLOTS;i++) {
        if (!_wcsnicmp(name,discs[i].file,wcslen(discs[i].file)-4)) {
            if (s->status[i]==ABSENT) s->status[i]=INCORRECT;
            return;
        }
    }
    if (explicitDrop) s->rejected=TRUE;
}

static void inspect_folder(Scan *s,const wchar_t *dir) {
    WIN32_FIND_DATAW data;
    wchar_t path[MAX_PATH];
    DWORD attrs=GetFileAttributesW(dir);
    if (!*dir || wcslen(dir)+3>=MAX_PATH || attrs==INVALID_FILE_ATTRIBUTES ||
        (attrs&FILE_ATTRIBUTE_REPARSE_POINT)) return;
    swprintf(path,MAX_PATH,L"%ls\\*",dir);
    HANDLE list=FindFirstFileW(path,&data);
    if (list==INVALID_HANDLE_VALUE) return;
    do {
        if (data.dwFileAttributes&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT)) continue;
        if (wcslen(dir)+wcslen(data.cFileName)+2>MAX_PATH) continue;
        swprintf(path,MAX_PATH,L"%ls\\%ls",dir,data.cFileName);
        consider(s,path,FALSE);
    } while (FindNextFileW(list,&data));
    FindClose(list);
}

static DWORD WINAPI scan_files(void *context) {
    Scan *s=context;
    wchar_t dir[MAX_PATH];
    if (s->refresh) ZeroMemory(checked,sizeof(checked));
    for (int i=0;i<MAX_DROPS;i++) if (*s->drops[i]) consider(s,s->drops[i],TRUE);
    swprintf(dir,MAX_PATH,L"%ls\\Importar",s->root);
    inspect_folder(s,dir);
    swprintf(dir,MAX_PATH,L"%ls\\data\\discs",s->root);
    inspect_folder(s,dir);
    inspect_folder(s,s->downloads);
    if (!PostMessageW(s->target,SCANNED,0,(LPARAM)s)) free(s);
    return 0;
}
