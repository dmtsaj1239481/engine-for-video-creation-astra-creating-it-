"""Private worker for eSpeak NG's process-global C API. One process per voice."""

import ctypes as C
import json
import os
import sys
import wave

import espeakng_loader as loader


class Event(C.Structure):
    # ABI from espeak-ng/speak_lib.h. id is a union of an int, a string, or a pointer.
    _fields_ = [
        ("type", C.c_int),
        ("uid", C.c_uint),
        ("pos", C.c_int),
        ("length", C.c_int),
        ("ms", C.c_int),
        ("sample", C.c_int),
        ("user", C.c_void_p),
        ("id", C.c_char * 8),
    ]


def speak(text, voice, path):
    lib = C.CDLL(loader.get_library_path())
    lib.espeak_Initialize.argtypes = [C.c_int, C.c_int, C.c_char_p, C.c_int]
    lib.espeak_SetVoiceByName.argtypes = [C.c_char_p]
    lib.espeak_Synth.argtypes = [
        C.c_char_p,
        C.c_size_t,
        C.c_uint,
        C.c_int,
        C.c_uint,
        C.c_uint,
        C.c_void_p,
        C.c_void_p,
    ]
    # AUDIO_OUTPUT_SYNCHRONOUS=2. The callback runs on this thread.
    rate = lib.espeak_Initialize(2, 0, os.fsencode(loader.get_data_path()), 0)
    if rate <= 0:
        raise RuntimeError("eSpeak NG initialization failed.")
    if lib.espeak_SetVoiceByName(voice.encode("utf-8")):
        raise ValueError(f"eSpeak NG voice {voice!r} unavailable.")
    lib.espeak_SetParameter(1, 157, 0)  # espeakRATE in words per minute
    data = text.encode("utf-8")
    times = []
    with wave.open(path, "wb") as f:
        f.setparams((1, 2, rate, 0, "NONE", ""))
        errors = []

        @C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_int, C.POINTER(Event))
        def receive(buffer, count, events):
            try:
                if buffer and count > 0:
                    f.writeframesraw(C.string_at(buffer, 2 * count))
                i = 0
                while events and events[i].type:
                    event = events[i]
                    if event.type == 1 and event.length > 0:
                        times.append((event.pos - 1, event.length, event.ms))
                    i += 1
            except Exception as exc:  # noqa: BLE001 - callbacks cannot propagate exceptions.
                errors.append(exc)
                return 1
            return 0

        lib.espeak_SetSynthCallback.restype = None
        lib.espeak_SetSynthCallback(receive)
        # POS_CHARACTER=1, espeakCHARS_UTF8=1, no markup or phoneme expansion.
        code = lib.espeak_Synth(data, len(data) + 1, 0, 1, 0, 1, None, None)
        if errors:
            raise errors[0]
        if code or not f.getnframes():
            raise RuntimeError("No speech from eSpeak NG.")

    with open(path + ".events", "w", encoding="utf8") as fp:
        json.dump(times, fp)


if __name__ == "__main__":
    speak(sys.stdin.buffer.read().decode("utf-8"), sys.argv[1], sys.argv[2])
