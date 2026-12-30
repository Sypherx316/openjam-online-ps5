// SDL3 audio for the PS5: the main output port, 16-bit 7.1 at 48 kHz (stereo if refused),
// and the voice input of the player who started the game (controller microphone or headset,
// whichever the console has selected), 16-bit mono at 16 kHz.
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
int sceUserServiceInitialize(void *);
int sceUserServiceGetInitialUser(int *);

// The SDK has no library for these: enlazar.sh makes the stub that names the imports.
int sceAudioInOpen(int, int, int, uint32_t, uint32_t, uint32_t);
int sceAudioInInput(int, void *);
int sceAudioInClose(int);

#define PS5_MIC_FRAMES 256  // the block the voice input takes at 16 kHz

// sceAudioOutOutput returns while the port is still reading the block it was given, so the next
// one is written elsewhere.
#define PS5_AUDIO_BLOCKS 4

// sceAudioOutOpen sample formats. The 8-channel "standard" one takes SDL's order:
// FL FR FC LFE BL BR SL SR. The console folds it down to what the TV or receiver has.
#define PS5_OUT_S16_STEREO 1
#define PS5_OUT_S16_8CH_STD 6

struct SDL_PrivateAudioData
{
    int handle;
    Uint8 *buffer;  // PS5_AUDIO_BLOCKS blocks of device->buffer_size bytes
    int next;
    Sint16 mic[PS5_MIC_FRAMES];
    int mic_bytes;  // captured and not yet handed to SDL
    bool mic_error;
};

static int PS5_OpenMicPort(bool log)
{
    int user = -1;
    sceUserServiceInitialize(NULL);  // Fails when already initialized, which is fine.
    if (sceUserServiceGetInitialUser(&user) != 0) {
        return -1;
    }
    // Type 0 is the voice chat input; 1, the general one, in case the console refuses it.
    int handle = -1;
    for (int type = 0; type < 2 && handle < 0; ++type) {
        handle = sceAudioInOpen(user, type, 0, PS5_MIC_FRAMES, 16000, 0);
        if (log) {
            fprintf(stderr, "boot: audio in open type %d: 0x%08x\n", type, (unsigned)handle);
        }
    }
    return handle;
}

static bool PS5AUDIO_OpenRecording(SDL_AudioDevice *device)
{
    device->spec.format = SDL_AUDIO_S16LE;
    device->spec.channels = 1;
    device->spec.freq = 16000;
    device->sample_frames = PS5_MIC_FRAMES;
    SDL_UpdatedAudioDeviceFormat(device);

    device->hidden->handle = PS5_OpenMicPort(true);
    if (device->hidden->handle < 0) {
        return SDL_SetError("sceAudioInOpen: 0x%08x", (unsigned)device->hidden->handle);
    }
    return true;
}

static bool PS5AUDIO_WaitRecordingDevice(SDL_AudioDevice *device)
{
    struct SDL_PrivateAudioData *hidden = device->hidden;
    // Blocks for one block.
    const int result = hidden->handle < 0 ? -1 : sceAudioInInput(hidden->handle, hidden->mic);
    if (result < 0) {
        // The controller may have been turned off: nothing is captured until the port opens again.
        if (!hidden->mic_error) {
            fprintf(stderr, "boot: audio input 0x%08x\n", (unsigned)result);
            hidden->mic_error = true;
        }
        SDL_Delay(500);
        if (hidden->handle >= 0) {
            sceAudioInClose(hidden->handle);
        }
        hidden->handle = PS5_OpenMicPort(false);
        hidden->mic_bytes = 0;
    } else {
        hidden->mic_error = false;
        // The samples read; a console that answers 0 for a full block is taken at its word.
        const int frames = result > 0 ? SDL_min(result, PS5_MIC_FRAMES) : PS5_MIC_FRAMES;
        hidden->mic_bytes = frames * (int)sizeof(Sint16);
    }
    return true;
}

static int PS5AUDIO_RecordDevice(SDL_AudioDevice *device, void *buffer, int buflen)
{
    struct SDL_PrivateAudioData *hidden = device->hidden;
    const int bytes = SDL_min(buflen, hidden->mic_bytes);
    SDL_memcpy(buffer, hidden->mic, (size_t)bytes);
    hidden->mic_bytes = 0;
    return bytes;
}

static void PS5AUDIO_FlushRecording(SDL_AudioDevice *device)
{
    device->hidden->mic_bytes = 0;
}

static bool PS5AUDIO_OpenDevice(SDL_AudioDevice *device)
{
    device->hidden = (struct SDL_PrivateAudioData *)SDL_calloc(1, sizeof(*device->hidden));
    if (!device->hidden) {
        return false;
    }
    if (device->recording) {
        return PS5AUDIO_OpenRecording(device);
    }
    device->spec.format = SDL_AUDIO_S16LE;
    device->spec.channels = 8;
    device->spec.freq = 48000;
    // The smallest block the port takes (256 to 2048, in steps of 256), which is also the engine's
    // own frame: asked for 1024, it had only half of them and the rest was silence (28-dic).
    device->sample_frames = 256;
    SDL_UpdatedAudioDeviceFormat(device);

    device->hidden->handle = sceAudioOutOpen(0xFF, 0, 0, (unsigned)device->sample_frames, 48000,
                                             PS5_OUT_S16_8CH_STD);
    if (device->hidden->handle <= 0) {
        fprintf(stderr, "boot: audio 7.1 refused 0x%08x, using stereo\n", (unsigned)device->hidden->handle);
        device->spec.channels = 2;
        SDL_UpdatedAudioDeviceFormat(device);
        device->hidden->handle = sceAudioOutOpen(0xFF, 0, 0, (unsigned)device->sample_frames, 48000,
                                                 PS5_OUT_S16_STEREO);
    }
    // Bring-up: the start stops where the sound begins (28-dic).
    fprintf(stderr, "boot: audio open 0x%08x, %d frames, %d channels\n", (unsigned)device->hidden->handle,
            device->sample_frames, device->spec.channels);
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
        if (device->recording) {
            if (device->hidden->handle >= 0) {
                sceAudioInClose(device->hidden->handle);
            }
        } else if (device->hidden->handle > 0) {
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
    impl->WaitRecordingDevice = PS5AUDIO_WaitRecordingDevice;
    impl->RecordDevice = PS5AUDIO_RecordDevice;
    impl->FlushRecording = PS5AUDIO_FlushRecording;
    impl->HasRecordingSupport = true;
    impl->OnlyHasDefaultRecordingDevice = true;
    return true;
}

AudioBootStrap PRIVATEAUDIO_bootstrap = { "ps5", "PS5 audio out", PS5AUDIO_Init, false, false };

#endif  // SDL_AUDIO_DRIVER_PRIVATE
