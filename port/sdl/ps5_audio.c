// SDL3 audio for the PS5: the main output port, 16-bit stereo at 48 kHz (as the probe played).
// Plugged into SDL's SDL_AUDIO_DRIVER_PRIVATE slot.
#include "SDL_internal.h"

#ifdef SDL_AUDIO_DRIVER_PRIVATE

#include "audio/SDL_audiodev_c.h"
#include "audio/SDL_sysaudio.h"

#include <stdio.h>

int sceAudioOutInit(void);
int sceAudioOutOpen(int, int, int, unsigned, unsigned, unsigned);
int sceAudioOutOutput(int, const void *);
int sceAudioOutClose(int);

// sceAudioOutOutput returns while the port is still reading the block it was given, so the next
// one is written elsewhere.
#define PS5_AUDIO_BLOCKS 4

struct SDL_PrivateAudioData
{
    int handle;
    Uint8 *buffer;  // PS5_AUDIO_BLOCKS blocks of device->buffer_size bytes
    int next;
};

static bool PS5AUDIO_OpenDevice(SDL_AudioDevice *device)
{
    device->hidden = (struct SDL_PrivateAudioData *)SDL_calloc(1, sizeof(*device->hidden));
    if (!device->hidden) {
        return false;
    }
    device->spec.format = SDL_AUDIO_S16LE;
    device->spec.channels = 2;
    device->spec.freq = 48000;
    // The smallest block the port takes (256 to 2048, in steps of 256), which is also the engine's
    // own frame: asked for 1024, it had only half of them and the rest was silence (28-dic).
    device->sample_frames = 256;
    SDL_UpdatedAudioDeviceFormat(device);

    device->hidden->handle = sceAudioOutOpen(0xFF, 0, 0, (unsigned)device->sample_frames, 48000, 1);
    // Bring-up: the start stops where the sound begins (28-dic).
    fprintf(stderr, "boot: audio open 0x%08x, %d frames\n", (unsigned)device->hidden->handle,
            device->sample_frames);
    if (device->hidden->handle <= 0) {
        return SDL_SetError("sceAudioOutOpen: 0x%08x", (unsigned)device->hidden->handle);
    }
    device->hidden->buffer = (Uint8 *)SDL_calloc(PS5_AUDIO_BLOCKS, device->buffer_size);
    return device->hidden->buffer != NULL;
}

static bool PS5AUDIO_WaitDevice(SDL_AudioDevice *device)
{
    return true;  // sceAudioOutOutput blocks until the port takes the block.
}

static bool PS5AUDIO_PlayDevice(SDL_AudioDevice *device, const Uint8 *buffer, int buflen)
{
    const int result = sceAudioOutOutput(device->hidden->handle, buffer);
    device->hidden->next = (device->hidden->next + 1) % PS5_AUDIO_BLOCKS;
    if (result < 0) {
        fprintf(stderr, "boot: audio output 0x%08x\n", (unsigned)result);
    }
    return result >= 0;
}

static Uint8 *PS5AUDIO_GetDeviceBuf(SDL_AudioDevice *device, int *buffer_size)
{
    return device->hidden->buffer + (size_t)device->hidden->next * device->buffer_size;
}

static void PS5AUDIO_CloseDevice(SDL_AudioDevice *device)
{
    if (device->hidden) {
        if (device->hidden->handle > 0) {
            sceAudioOutOutput(device->hidden->handle, NULL);
            sceAudioOutClose(device->hidden->handle);
        }
        SDL_free(device->hidden->buffer);
        SDL_free(device->hidden);
        device->hidden = NULL;
    }
}

static bool PS5AUDIO_Init(SDL_AudioDriverImpl *impl)
{
    sceAudioOutInit();  // Fails when already initialized, which is fine.
    impl->OpenDevice = PS5AUDIO_OpenDevice;
    impl->WaitDevice = PS5AUDIO_WaitDevice;
    impl->PlayDevice = PS5AUDIO_PlayDevice;
    impl->GetDeviceBuf = PS5AUDIO_GetDeviceBuf;
    impl->CloseDevice = PS5AUDIO_CloseDevice;
    impl->OnlyHasDefaultPlaybackDevice = true;
    return true;
}

AudioBootStrap PRIVATEAUDIO_bootstrap = { "ps5", "PS5 audio out", PS5AUDIO_Init, false, false };

#endif  // SDL_AUDIO_DRIVER_PRIVATE
