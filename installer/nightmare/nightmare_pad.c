#include <CoreFoundation/CoreFoundation.h>
#include <IOKit/IOKitLib.h>
#include <IOKit/IOCFPlugIn.h>
#include <IOKit/usb/IOUSBLib.h>
#include <stdio.h>
#include <unistd.h>
#include <stdint.h>
typedef IOUSBInterfaceInterface **USB;
static USB connectPad(UInt8 *pipe) {
    io_iterator_t it;
    if (IOServiceGetMatchingServices(kIOMainPortDefault, IOServiceMatching("IOUSBHostInterface"),
                                     &it))
        return NULL;
    io_service_t s;
    USB ret = NULL;
    while ((s = IOIteratorNext(it))) {
        int ok = 1;
        CFStringRef keys[] = {CFSTR("idVendor"), CFSTR("idProduct"), CFSTR("bInterfaceNumber"),
                              CFSTR("bInterfaceClass")};
        int vals[] = {0x3537, 0x1040, 0, 255};
        for (int i = 0; i < 4; i++) {
            int x = -1;
            CFNumberRef n = IORegistryEntryCreateCFProperty(s, keys[i], 0, 0);
            if (n) {
                CFNumberGetValue(n, kCFNumberIntType, &x);
                CFRelease(n);
            }
            if (x != vals[i]) {
                ok = 0;
                break;
            }
        }
        if (!ok) {
            IOObjectRelease(s);
            continue;
        }
        IOCFPlugInInterface **p = NULL;
        SInt32 score;
        IOReturn r = IOCreatePlugInInterfaceForService(s, kIOUSBInterfaceUserClientTypeID,
                                                       kIOCFPlugInInterfaceID, &p, &score);
        IOObjectRelease(s);
        if (r || !p)
            continue;
        USB u = NULL;
        (*p)->QueryInterface(p, CFUUIDGetUUIDBytes(kIOUSBInterfaceInterfaceID), (LPVOID *)&u);
        (*p)->Release(p);
        if (!u)
            continue;
        r = (*u)->USBInterfaceOpen(u);
        if (r) {
            fprintf(stderr, "open %x\n", r);
            (*u)->Release(u);
            continue;
        }
        for (UInt8 i = 1; i <= 2; i++) {
            UInt8 dir, num, type, interval;
            UInt16 size;
            if (!(*u)->GetPipeProperties(u, i, &dir, &num, &type, &size, &interval) &&
                dir == kUSBIn && type == kUSBInterrupt) {
                fprintf(stderr, "USB pad endpoint %d interval %d size %d\n", num, interval, size);
                *pipe = i;
                ret = u;
                break;
            }
        }
        if (ret)
            break;
        (*u)->USBInterfaceClose(u);
        (*u)->Release(u);
    }
    IOObjectRelease(it);
    return ret;
}
#include <pthread.h>
#include <string.h>

static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static uint16_t held, tapped;
static int16_t axes[6];
static int connected;

static void receive(const UInt8 *b) {
    uint16_t buttons = b[2] | (b[3] << 8);
    pthread_mutex_lock(&lock);
    tapped |= buttons & ~held;
    held = buttons;
    for (int i = 0; i < 4; i++) {
        int16_t v = b[6 + i * 2] | (b[7 + i * 2] << 8);
        axes[i] = (i % 2) ? (v == INT16_MIN ? INT16_MAX : -v) : v;
    }
    for (int i = 0; i < 2; i++)
        axes[4 + i] = b[4 + i] * 257 - 32768;
    connected = 1;
    pthread_mutex_unlock(&lock);
}

static void *read_loop(void *unused) {
    for (;;) {
        UInt8 pipe = 0;
        USB u = connectPad(&pipe);
        if (u) {
            for (;;) {
                UInt8 b[64];
                UInt32 size = sizeof(b);
                if ((*u)->ReadPipe(u, pipe, b, &size))
                    break;
                if (size == 20 && !b[0] && b[1] == 20)
                    receive(b);
            }
            pthread_mutex_lock(&lock);
            connected = held = tapped = 0;
            pthread_mutex_unlock(&lock);
            (*u)->USBInterfaceClose(u);
            (*u)->Release(u);
        }
        usleep(600000);
    }
    return NULL;
}
static void start(void) {
    pthread_t reader;
    if (!pthread_create(&reader, NULL, read_loop, NULL))
        pthread_detach(reader);
}

int poll_pad(int16_t *out) {
    static pthread_once_t once = PTHREAD_ONCE_INIT;
    pthread_once(&once, start);
    pthread_mutex_lock(&lock);
    int result = connected ? (held | tapped) : -1;
    tapped = 0;
    memcpy(out, axes, sizeof(axes));
    pthread_mutex_unlock(&lock);
    return result;
}
