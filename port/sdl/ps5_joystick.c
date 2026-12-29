// SDL3 gamepad for the PS5: the first user's controller, through scePad.
// Plugged into SDL's SDL_JOYSTICK_PRIVATE slot. One controller for now.
#include "SDL_internal.h"

#ifdef SDL_JOYSTICK_PRIVATE

#include "joystick/SDL_joystick_c.h"
#include "joystick/SDL_sysjoystick.h"

int sceUserServiceInitialize(void *);
int sceUserServiceGetInitialUser(int *);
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

static int pad = -1;
static SDL_JoystickID instance;

static bool PS5_JoystickInit(void)
{
    int user = -1;
    sceUserServiceInitialize(NULL);  // Fails when already initialized, which is fine.
    if (sceUserServiceGetInitialUser(&user) == 0 && scePadInit() == 0) {
        pad = scePadOpen(user, 0, 0, NULL);
    }
    if (pad >= 0) {
        instance = SDL_GetNextObjectID();
        SDL_PrivateJoystickAdded(instance);
    }
    return true;
}

static int PS5_JoystickGetCount(void)
{
    return pad >= 0 ? 1 : 0;
}

static void PS5_JoystickDetect(void)
{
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
    return NULL;
}

static int PS5_JoystickGetDeviceSteamVirtualGamepadSlot(int device_index)
{
    return -1;
}

static int PS5_JoystickGetDevicePlayerIndex(int device_index)
{
    return 0;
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
    return instance;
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
    return scePadSetVibration(pad, motors) == 0;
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
    if (scePadReadState(pad, &data) != 0) {
        return;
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
    if (pad >= 0) {
        scePadClose(pad);
        pad = -1;
    }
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
