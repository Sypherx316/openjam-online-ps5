// SDL3 gamepad for the PS5, through scePad: one controller per signed-in user, up to four.
// While an online session is open only the first two play.
// Plugged into SDL's SDL_JOYSTICK_PRIVATE slot.
#include "SDL_internal.h"

#ifdef SDL_JOYSTICK_PRIVATE

#include "joystick/SDL_joystick_c.h"
#include "joystick/SDL_sysjoystick.h"

int sceUserServiceInitialize(void *);
int sceUserServiceGetInitialUser(int *);
int sceUserServiceGetLoginUserIdList(int *);
int scePadInit(void);
int scePadOpen(int, int, int, const void *);
int scePadReadState(int, void *);
int scePadClose(int);
int scePadSetVibration(int, const void *);

// The start of ScePadData; the console writes less than the padding holds.
typedef struct
{
    Uint32 buttons;
    Uint8 lx, ly, rx, ry, l2, r2;
    Uint8 rest[1014];
} PS5PadData;

// ScePadData bits, in the order of SDL's gamepad buttons. The touch pad click is "back".
static const Uint32 kButtons[] = {
    0x4000, 0x2000, 0x8000, 0x1000,  // cross, circle, square, triangle
    0x100000, 0x10000, 0x0008,       // touch pad, PS, options
    0x0002, 0x0004, 0x0400, 0x0800,  // L3, R3, L1, R1
    0x0010, 0x0040, 0x0080, 0x0020,  // up, down, left, right
};
#define PS5_BUTTONS ((int)SDL_arraysize(kButtons))
#define PS5_AXES    6

#define PS5_MAX_PADS     4
#define PS5_ONLINE_PADS  2

// Number of open online sessions, kept by the engine (xgi_app.cpp, added by parche.py).
volatile int openjam_ps5_online = 0;

typedef struct
{
    int user;
    int handle;
    SDL_JoystickID instance;
    char path[16];
} PS5Pad;

static PS5Pad pads[PS5_MAX_PADS];  // the first pad_count, in the order the users arrived
static int pad_count = 0;
static Uint64 next_scan = 0;

static int PS5_FindUser(int user)
{
    for (int i = 0; i < pad_count; ++i) {
        if (pads[i].user == user) {
            return i;
        }
    }
    return -1;
}

static void PS5_AddUser(int user)
{
    if (user < 0 || pad_count >= PS5_MAX_PADS || PS5_FindUser(user) >= 0) {
        return;
    }
    const int handle = scePadOpen(user, 0, 0, NULL);
    if (handle < 0) {
        return;
    }
    PS5Pad *added = &pads[pad_count];
    added->user = user;
    added->handle = handle;
    added->instance = SDL_GetNextObjectID();
    // Every DualSense looks alike: the path is what tells them apart.
    SDL_snprintf(added->path, sizeof(added->path), "ps5pad%08x", (unsigned)user);
    ++pad_count;
    SDL_PrivateJoystickAdded(added->instance);
}

static void PS5_RemovePad(int index)
{
    const SDL_JoystickID gone = pads[index].instance;
    scePadClose(pads[index].handle);
    for (int i = index; i + 1 < pad_count; ++i) {
        pads[i] = pads[i + 1];
    }
    --pad_count;
    SDL_PrivateJoystickRemoved(gone);
}

// Follows the users who sign in and out while the game runs.
static void PS5_ScanUsers(void)
{
    int users[PS5_MAX_PADS] = { -1, -1, -1, -1 };
    if (sceUserServiceGetLoginUserIdList(users) != 0) {
        return;
    }
    for (int i = pad_count - 1; i >= 0; --i) {
        bool signed_in = false;
        for (int u = 0; u < PS5_MAX_PADS; ++u) {
            signed_in = signed_in || users[u] == pads[i].user;
        }
        if (!signed_in) {
            PS5_RemovePad(i);
        }
    }
    for (int u = 0; u < PS5_MAX_PADS; ++u) {
        PS5_AddUser(users[u]);
    }
}

static int PS5_FindInstance(SDL_JoystickID instance)
{
    for (int i = 0; i < pad_count; ++i) {
        if (pads[i].instance == instance) {
            return i;
        }
    }
    return -1;
}

static bool PS5_JoystickInit(void)
{
    int user = -1;
    sceUserServiceInitialize(NULL);  // Fails when already initialized, which is fine.
    if (scePadInit() != 0) {
        return true;
    }
    if (sceUserServiceGetInitialUser(&user) == 0) {
        PS5_AddUser(user);  // whoever started the game is player one
    }
    PS5_ScanUsers();
    return true;
}

static int PS5_JoystickGetCount(void)
{
    return pad_count;
}

static void PS5_JoystickDetect(void)
{
    const Uint64 now = SDL_GetTicks();
    if (now >= next_scan) {
        next_scan = now + 500;
        PS5_ScanUsers();
    }
}

static bool PS5_JoystickIsDevicePresent(Uint16 vendor_id, Uint16 product_id, Uint16 version, const char *name)
{
    return false;
}

static const char *PS5_JoystickGetDeviceName(int device_index)
{
    return "PS5 controller";
}

static const char *PS5_JoystickGetDevicePath(int device_index)
{
    return pads[device_index].path;
}

static int PS5_JoystickGetDeviceSteamVirtualGamepadSlot(int device_index)
{
    return -1;
}

static int PS5_JoystickGetDevicePlayerIndex(int device_index)
{
    return -1;  // the engine hands out the player numbers
}

static void PS5_JoystickSetDevicePlayerIndex(int device_index, int player_index)
{
}

static SDL_GUID PS5_JoystickGetDeviceGUID(int device_index)
{
    return SDL_CreateJoystickGUIDForName("PS5 controller");
}

static SDL_JoystickID PS5_JoystickGetDeviceInstanceID(int device_index)
{
    return pads[device_index].instance;
}

static bool PS5_JoystickOpen(SDL_Joystick *joystick, int device_index)
{
    joystick->nbuttons = PS5_BUTTONS;
    joystick->naxes = PS5_AXES;
    SDL_SetBooleanProperty(SDL_GetJoystickProperties(joystick), SDL_PROP_JOYSTICK_CAP_RUMBLE_BOOLEAN, true);
    return true;
}

static bool PS5_JoystickRumble(SDL_Joystick *joystick, Uint16 low, Uint16 high)
{
    const Uint8 motors[2] = { (Uint8)(low >> 8), (Uint8)(high >> 8) };
    const int index = PS5_FindInstance(joystick->instance_id);
    return index >= 0 && scePadSetVibration(pads[index].handle, motors) == 0;
}

static bool PS5_JoystickRumbleTriggers(SDL_Joystick *joystick, Uint16 left, Uint16 right)
{
    return SDL_Unsupported();
}

static bool PS5_JoystickSetLED(SDL_Joystick *joystick, Uint8 red, Uint8 green, Uint8 blue)
{
    return SDL_Unsupported();
}

static bool PS5_JoystickSendEffect(SDL_Joystick *joystick, const void *data, int size)
{
    return SDL_Unsupported();
}

static bool PS5_JoystickSetSensorsEnabled(SDL_Joystick *joystick, bool enabled)
{
    return SDL_Unsupported();
}

static void PS5_JoystickUpdate(SDL_Joystick *joystick)
{
    static PS5PadData data;
    const int index = PS5_FindInstance(joystick->instance_id);
    if (index < 0 || scePadReadState(pads[index].handle, &data) != 0) {
        return;
    }
    if (SDL_GetJoystickPlayerIndex(joystick) >= PS5_ONLINE_PADS && openjam_ps5_online > 0) {
        data.buttons = 0;
        data.lx = data.ly = data.rx = data.ry = 128;
        data.l2 = data.r2 = 0;
    }
    const Uint64 now = SDL_GetTicksNS();
    const Uint8 axes[PS5_AXES] = { data.lx, data.ly, data.rx, data.ry, data.l2, data.r2 };
    for (int i = 0; i < PS5_BUTTONS; ++i) {
        SDL_SendJoystickButton(now, joystick, (Uint8)i, (data.buttons & kButtons[i]) != 0);
    }
    for (int i = 0; i < PS5_AXES; ++i) {
        SDL_SendJoystickAxis(now, joystick, (Uint8)i, (Sint16)(axes[i] * 257 - 32768));
    }
}

static void PS5_JoystickClose(SDL_Joystick *joystick)
{
}

static void PS5_JoystickQuit(void)
{
    for (int i = 0; i < pad_count; ++i) {
        scePadClose(pads[i].handle);
    }
    pad_count = 0;
}

static bool PS5_JoystickGetGamepadMapping(int device_index, SDL_GamepadMapping *out)
{
    SDL_InputMapping *const buttons[] = {
        &out->a, &out->b, &out->x, &out->y, &out->back, &out->guide, &out->start,
        &out->leftstick, &out->rightstick, &out->leftshoulder, &out->rightshoulder,
        &out->dpup, &out->dpdown, &out->dpleft, &out->dpright,
    };
    SDL_InputMapping *const axes[] = {
        &out->leftx, &out->lefty, &out->rightx, &out->righty, &out->lefttrigger, &out->righttrigger,
    };
    for (int i = 0; i < PS5_BUTTONS; ++i) {
        buttons[i]->kind = EMappingKind_Button;
        buttons[i]->target = (Uint8)i;
    }
    for (int i = 0; i < PS5_AXES; ++i) {
        axes[i]->kind = EMappingKind_Axis;
        axes[i]->target = (Uint8)i;
    }
    return true;
}

SDL_JoystickDriver SDL_PRIVATE_JoystickDriver = {
    PS5_JoystickInit,
    PS5_JoystickGetCount,
    PS5_JoystickDetect,
    PS5_JoystickIsDevicePresent,
    PS5_JoystickGetDeviceName,
    PS5_JoystickGetDevicePath,
    PS5_JoystickGetDeviceSteamVirtualGamepadSlot,
    PS5_JoystickGetDevicePlayerIndex,
    PS5_JoystickSetDevicePlayerIndex,
    PS5_JoystickGetDeviceGUID,
    PS5_JoystickGetDeviceInstanceID,
    PS5_JoystickOpen,
    PS5_JoystickRumble,
    PS5_JoystickRumbleTriggers,
    PS5_JoystickSetLED,
    PS5_JoystickSendEffect,
    PS5_JoystickSetSensorsEnabled,
    PS5_JoystickUpdate,
    PS5_JoystickClose,
    PS5_JoystickQuit,
    PS5_JoystickGetGamepadMapping,
};

#endif  // SDL_JOYSTICK_PRIVATE

// Not a joystick matter: SDL calls this on shutdown, and the console has no GTK to close.
void SDL_Gtk_Quit(void)
{
}
