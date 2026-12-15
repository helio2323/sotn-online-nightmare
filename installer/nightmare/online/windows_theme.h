// One fixed-size Win32 wizard. Keep native button semantics, tab order and
// screen reader labels. Only the paint layer is custom.
#include <wincodec.h>
#include <dwmapi.h>
enum { WIDTH=884, HEIGHT=568, RAIL=292, LEFT=324, RIGHT=852 };
#define NIGHT RGB(18,16,31)
#define PANEL RGB(32,28,49)
#define LINE RGB(74,65,89)
#define IVORY RGB(255,241,215)
#define MUTED RGB(199,190,213)
#define GOLD RGB(248,200,132)
#define JADE RGB(128,227,196)
#define ROSE RGB(255,152,164)

static HFONT display, caption, brand;
static HBRUSH field;
static HWND hot;
static HBITMAP castle;

static HFONT face(int size,int weight,const wchar_t *family) {
    return CreateFontW(-size,0,0,0,weight,0,0,0,DEFAULT_CHARSET,0,0,CLEARTYPE_QUALITY,0,family);
}

// The launcher's original eclipse.png is stored unchanged in the EXE.
// Decode once with Windows Imaging Component, crop to the towers at the right.
static HBITMAP load_castle(HINSTANCE module) {
    HRSRC src=FindResourceW(module,MAKEINTRESOURCEW(103),RT_RCDATA);
    if (!src) return NULL;
    BYTE *bytes=LockResource(LoadResource(module,src));
    DWORD size=SizeofResource(module,src);
    IWICImagingFactory *factory=NULL;
    IWICStream *stream=NULL;
    IWICBitmapDecoder *decoder=NULL;
    IWICBitmapFrameDecode *frame=NULL;
    IWICFormatConverter *converter=NULL;
    IWICBitmapScaler *scaler=NULL;
    HBITMAP result=NULL;
    BITMAPINFO info={.bmiHeader={sizeof(BITMAPINFOHEADER),RAIL,-HEIGHT,1,32,BI_RGB}};
    WICRect region={HEIGHT*3/2-RAIL-5,0,RAIL,HEIGHT};
    BYTE *pixels=NULL;
    if (!bytes || !size ||
        FAILED(CoCreateInstance(&CLSID_WICImagingFactory,NULL,CLSCTX_INPROC_SERVER,
                                &IID_IWICImagingFactory,(void**)&factory)) ||
        FAILED(IWICImagingFactory_CreateStream(factory,&stream)) ||
        FAILED(IWICStream_InitializeFromMemory(stream,bytes,size)) ||
        FAILED(IWICImagingFactory_CreateDecoderFromStream(factory,(IStream*)stream,NULL,
                WICDecodeMetadataCacheOnLoad,&decoder)) ||
        FAILED(IWICBitmapDecoder_GetFrame(decoder,0,&frame)) ||
        FAILED(IWICImagingFactory_CreateFormatConverter(factory,&converter)) ||
        FAILED(IWICFormatConverter_Initialize(converter,(IWICBitmapSource*)frame,
                &GUID_WICPixelFormat32bppBGR,WICBitmapDitherTypeNone,NULL,0,WICBitmapPaletteTypeCustom)) ||
        FAILED(IWICImagingFactory_CreateBitmapScaler(factory,&scaler)) ||
        FAILED(IWICBitmapScaler_Initialize(scaler,(IWICBitmapSource*)converter,HEIGHT*3/2,HEIGHT,
                WICBitmapInterpolationModeFant))) goto done;
    result=CreateDIBSection(NULL,&info,DIB_RGB_COLORS,(void**)&pixels,NULL,0);
    if (!result || FAILED(IWICBitmapScaler_CopyPixels(scaler,&region,RAIL*4,RAIL*HEIGHT*4,pixels))) {
        if (result) DeleteObject(result);
        result=NULL;
        goto done;
    }
    for (int y=255;y<HEIGHT;y++) {
        int veil=min(232,(y-255)*3/2);
        const int base[3]={26,10,12};
        for (int x=0;x<RAIL;x++) {
            BYTE *p=pixels+4*(y*RAIL+x);
            for (int c=0;c<3;c++) p[c]=(p[c]*(255-veil)+base[c]*veil)/255;
        }
    }
done:
    if (scaler) IWICBitmapScaler_Release(scaler);
    if (converter) IWICFormatConverter_Release(converter);
    if (frame) IWICBitmapFrameDecode_Release(frame);
    if (decoder) IWICBitmapDecoder_Release(decoder);
    if (stream) IWICStream_Release(stream);
    if (factory) IWICImagingFactory_Release(factory);
    return result;
}

static void block(HDC dc,RECT r,COLORREF color) {
    SetDCBrushColor(dc,color);
    FillRect(dc,&r,GetStockObject(DC_BRUSH));
}
static void outline(HDC dc,RECT r,COLORREF color) {
    SetDCBrushColor(dc,color);
    FrameRect(dc,&r,GetStockObject(DC_BRUSH));
}
static void stroke(HDC dc,int x,int y,int x2,int y2,COLORREF color) {
    SelectObject(dc,GetStockObject(DC_PEN));
    SetDCPenColor(dc,color);
    MoveToEx(dc,x,y,NULL);LineTo(dc,x2,y2);
}
static void gem(HDC dc,int x,int y,int r,COLORREF color) {
    POINT corners[]={{x,y-r},{x+r,y},{x,y+r},{x-r,y}};
    SelectObject(dc,GetStockObject(DC_PEN));SetDCPenColor(dc,color);
    SelectObject(dc,GetStockObject(DC_BRUSH));SetDCBrushColor(dc,color);
    Polygon(dc,corners,4);
}
static void lettering(HDC dc,RECT r,const wchar_t *value,HFONT type,COLORREF color,UINT align) {
    SetBkMode(dc,TRANSPARENT);
    SetTextColor(dc,color);
    SelectObject(dc,type);
    DrawTextW(dc,value,-1,&r,DT_SINGLELINE|DT_VCENTER|DT_NOPREFIX|align);
}
static void scene(HDC dc) {
    int old=SaveDC(dc);
    block(dc,(RECT){0,0,WIDTH,HEIGHT},NIGHT);
    if (castle) {
        HDC source=CreateCompatibleDC(dc);
        HGDIOBJ before=SelectObject(source,castle);
        BitBlt(dc,0,0,RAIL,HEIGHT,source,0,0,SRCCOPY);
        SelectObject(source,before);
        DeleteDC(source);
    }
    stroke(dc,RAIL,0,RAIL,HEIGHT,RGB(129,95,88));
    lettering(dc,(RECT){0,338,RAIL,367},L"S O T N    /    O N L I N E",caption,GOLD,DT_CENTER);
    lettering(dc,(RECT){0,366,RAIL,427},L"Nightmare",brand,IVORY,DT_CENTER);
    lettering(dc,(RECT){0,428,RAIL,450},L"E  D  I  T  I  O  N",smallBold,GOLD,DT_CENTER);
    stroke(dc,32,439,71,439,GOLD);gem(dc,71,439,3,GOLD);
    stroke(dc,221,439,260,439,GOLD);gem(dc,221,439,3,GOLD);
    lettering(dc,(RECT){0,510,RAIL,540},L"Beta v0.1 r15.1     ·     Windows x64",caption,MUTED,DT_CENTER);

    const wchar_t *steps[]={L"Destino",L"Arquivos",L"Instalação"};
    const int x[]={LEFT+8,LEFT+208,RIGHT-96};
    for (int i=0;i<3;i++) {
        COLORREF ink=i<page||ready?JADE:i==page?GOLD:MUTED;
        gem(dc,x[i],36,7,ink);
        if (i>=page && !ready) gem(dc,x[i],36,5,NIGHT);
        if (i==page && !ready) gem(dc,x[i],36,2,GOLD);
        lettering(dc,(RECT){x[i]+17,20,x[i]+99,52},steps[i],caption,ink,DT_LEFT);
        if (i<2) stroke(dc,x[i]+88,36,x[i+1]-20,36,i<page?RGB(67,130,119):LINE);
    }
    if (page==LOCATION) {
        block(dc,(RECT){LEFT,211,RIGHT-122,253},PANEL);
        outline(dc,(RECT){LEFT,211,RIGHT-122,253},GetFocus()==folder?GOLD:RGB(109,95,128));
        stroke(dc,LEFT,329,RIGHT,329,LINE);
    } else if (page==DISCS) {
        for (int i=0;i<3;i++) stroke(dc,LEFT,268+i*53,RIGHT,268+i*53,LINE);
    } else {
        lettering(dc,(RECT){LEFT,181,RIGHT-100,220},L"Progresso total",smallBold,IVORY,DT_LEFT);
    }
    stroke(dc,LEFT,492,RIGHT,492,LINE);
    RestoreDC(dc,old);
}

static void button_art(HWND item,HDC dc) {
    RECT r;GetClientRect(item,&r);
    int id=GetDlgCtrlID(item), y=r.bottom/2;
    BOOL mode=id==8||id==17, primary=id==2, drive=id>=20&&id<=22;
    BOOL checked=(mode||item==desk)&&SendMessageW(item,BM_GETCHECK,0,0)==BST_CHECKED;
    BOOL enabled=IsWindowEnabled(item), hover=enabled&&hot==item;
    BOOL pressed=(SendMessageW(item,BM_GETSTATE,0,0)&BST_PUSHED)!=0;
    COLORREF fill=NIGHT,ink=IVORY,edge=LINE;
    if (primary && enabled) {
        fill=pressed?RGB(221,163,99):hover?RGB(255,222,167):GOLD;
        ink=RGB(38,22,39);edge=fill;
    } else if (mode && checked) {
        fill=RGB(58,40,55);edge=ink=GOLD;
    } else if (item!=desk) {
        fill=pressed?LINE:hover?RGB(53,45,74):PANEL;
        edge=hover?GOLD:RGB(98,85,117);
        if (drive) {ink=GOLD;edge=hover?GOLD:NIGHT;fill=hover?PANEL:NIGHT;}
    }
    if (!enabled) {ink=RGB(162,151,179);edge=drive?NIGHT:LINE;}
    block(dc,r,fill);
    if (item!=desk) outline(dc,r,edge);
    RECT text=r;
    if (mode) {
        gem(dc,21,y,7,checked?GOLD:ink);
        gem(dc,21,y,5,fill);
        if (checked) gem(dc,21,y,3,GOLD);
        text.left=40;
    } else if (item==desk) {
        RECT box={1,y-8,18,y+9};
        outline(dc,box,hover||checked?GOLD:MUTED);
        if (checked) {
            stroke(dc,5,y,8,y+3,GOLD);stroke(dc,8,y+3,15,y-4,GOLD);
            stroke(dc,5,y+1,8,y+4,GOLD);stroke(dc,8,y+4,15,y-3,GOLD);
        }
        text.left=28;
    } else if (drive) {
        int x=r.right-14;
        stroke(dc,x-7,y+4,x+2,y-5,ink);stroke(dc,x-6,y-4,x+2,y-4,ink);
        stroke(dc,x+1,y-4,x+1,y+4,ink);
        text.right-=19;
    } else if (primary && enabled) {
        int x=r.right-22;
        stroke(dc,x-10,y,x+4,y,ink);stroke(dc,x-2,y-6,x+5,y+1,ink);
        stroke(dc,x-2,y+6,x+5,y-1,ink);text.right-=20;
    }
    wchar_t value[96];
    GetWindowTextW(item,value,96);
    lettering(dc,text,value,item==desk?font:smallBold,ink,mode||item==desk?DT_LEFT:DT_CENTER);
    if (GetFocus()==item && !(SendMessageW(item,WM_QUERYUISTATE,0,0)&UISF_HIDEFOCUS)) {
        InflateRect(&r,-4,-4);
        if (item==desk) r.left=24;
        outline(dc,r,primary?ink:JADE);
    }
}

static LRESULT CALLBACK paint_control(HWND item,UINT msg,WPARAM w,LPARAM l,UINT_PTR id,DWORD_PTR ref) {
    if (msg==WM_ERASEBKGND) return 1;
    if (msg==WM_PAINT || msg==WM_PRINTCLIENT) {
        PAINTSTRUCT ps;
        HDC dc=msg==WM_PAINT?BeginPaint(item,&ps):(HDC)w;
        int old=SaveDC(dc);
        if (item==bar) {
            RECT r; GetClientRect(item,&r);block(dc,r,LINE);
            r.right=(int)(r.right*SendMessageW(item,PBM_GETPOS,0,0)/100);
            block(dc,r,ready?JADE:GOLD);
        } else button_art(item,dc);
        RestoreDC(dc,old);
        if (msg==WM_PAINT) EndPaint(item,&ps);
        return 0;
    }
    if (msg==WM_SETCURSOR && item!=bar && IsWindowEnabled(item)) {
        SetCursor(LoadCursor(NULL,IDC_HAND));return TRUE;
    }
    if (msg==WM_MOUSEMOVE && hot!=item) {
        hot=item;
        TRACKMOUSEEVENT track={sizeof(track),TME_LEAVE,item,0};
        TrackMouseEvent(&track);
        InvalidateRect(item,NULL,FALSE);
    }
    if (msg==WM_MOUSELEAVE && hot==item) {hot=NULL;InvalidateRect(item,NULL,FALSE);}
    if (msg==WM_NCDESTROY) RemoveWindowSubclass(item,paint_control,id);
    LRESULT result=DefSubclassProc(item,msg,w,l);
    if (msg==BM_SETCHECK || msg==BM_SETSTATE || msg==WM_ENABLE || msg==WM_SETTEXT ||
        msg==WM_UPDATEUISTATE || msg==WM_SETFOCUS || msg==WM_KILLFOCUS || msg==PBM_SETPOS)
        InvalidateRect(item,NULL,FALSE);
    return result;
}
