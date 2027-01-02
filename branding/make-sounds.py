#!/usr/bin/python3
"""Makes RefluxOS's own sounds: the menu clicks and the startup chime.

Everything is synthesised here (sine tones with soft fades), so there is
nothing to license. Run from the repository's top folder:
    python3 branding/make-sounds.py
It writes the menu sounds into Home's folder and puts the chime into the
startup animation (needs ffmpeg).
"""
import math
import os
import struct
import subprocess
import wave

RATE = 48000
OUT = "system_files/usr/share/refluxos/home/sounds"
STARTUP = "system_files/usr/share/refluxos/animations/startup.webm"


def tone(notes, seconds, volume=0.5, attack=0.004, tail=4.0):
    """notes: [(frequency, start second, loudness)], each ringing out softly."""
    samples = [0.0] * int(RATE * seconds)
    for frequency, start, loud in notes:
        first = int(start * RATE)
        for i in range(first, len(samples)):
            t = (i - first) / RATE
            envelope = min(1.0, t / attack) * math.exp(-t * tail)
            wave_value = math.sin(2 * math.pi * frequency * t) + 0.25 * math.sin(4 * math.pi * frequency * t)
            samples[i] += wave_value * envelope * loud
    fade = int(RATE * 0.02)
    for i in range(fade):
        samples[-1 - i] *= i / fade
    peak = max(abs(s) for s in samples) or 1.0
    return [s / peak * volume for s in samples]


def save(name, samples):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(b"".join(struct.pack("<h", int(s * 32767)) for s in samples))
    return path


save("move.wav", tone([(880, 0, 1.0)], 0.07, volume=0.25, tail=60))
save("select.wav", tone([(660, 0, 1.0), (990, 0.05, 1.0)], 0.22, volume=0.4, tail=18))
save("back.wav", tone([(660, 0, 1.0), (440, 0.05, 1.0)], 0.2, volume=0.35, tail=20))
save("open.wav", tone([(523.25, 0, 1.0), (783.99, 0.06, 0.9)], 0.3, volume=0.35, tail=12))
# The startup chime: a slow rising chord that rings out under the animation.
chime = tone([(261.63, 0.6, 0.8), (392.00, 0.85, 0.8), (523.25, 1.1, 0.9), (659.25, 1.35, 1.0),
              (130.81, 0.6, 0.6)], 5.0, volume=0.55, attack=0.03, tail=1.1)
chime_path = save("../../animations/startup-chime.wav", chime)

tmp = STARTUP + ".new.webm"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", STARTUP, "-i", chime_path,
                "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "libvorbis",
                "-q:a", "5", "-ac", "2", "-shortest", "-fflags", "+bitexact",
                "-flags:a", "+bitexact", tmp], check=True)
os.replace(tmp, STARTUP)
os.remove(chime_path)
print("done")
