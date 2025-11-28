import json
import time

import numpy as np
import sounddevice as sd
from pynput import keyboard

letters = "abcdefghijklmnopqrstuvwxyz"

SAMPLING = 44100
dot_timing = 0.1


class SoundWizard(object):
    def __init__(self):
        self.name = "SoundWizard"
        self.message = "..-. "
        self.playing = False
        self.make_wave()

        self.listener = keyboard.Listener(
            on_press=self.on_press, on_release=self.on_release
        )
        self.listener.start()
        self.listener.join()

    def on_press(self, key):
        try:
            if key == keyboard.Key.space and not self.playing:
                self.playing = True
                sd.play(self.wave, SAMPLING)

            if key == keyboard.KeyCode.from_char("z"):
                # if key.char == "z":
                # print("GOT IT")
                self.play_dot()
            if key == keyboard.KeyCode.from_char("x"):
                self.play_dash()
        except AttributeError:
            print("FUCK")

    def on_release(self, key):
        try:
            if key == keyboard.Key.space and self.playing:
                self.playing = False
                sd.stop()
        except AttributeError:
            pass

    def play_dot(self):
        sd.play(self.wave, SAMPLING)
        time.sleep(dot_timing)
        sd.stop()

    def play_dash(self):
        sd.play(self.wave, SAMPLING)
        time.sleep(dot_timing * 3)
        sd.stop()

    def make_wave(self):
        # Samples per second
        sps = SAMPLING

        # Frequency / pitch
        freq_hz = 600.0

        # Duration
        duration_s = 5

        # Attenuation so the sound is reasonable
        atten = 0.3

        # NumpPy magic to calculate the waveform
        each_sample_number = np.arange(duration_s * sps)
        waveform = np.sin(2 * np.pi * each_sample_number * freq_hz / sps)
        waveform_quiet = waveform * atten
        self.wave = waveform_quiet
        return

        # dot_len is a "time unit"
        # dots are 1 time unit
        # dashes are 3 time units
        # space between letters is 3 time units
        # spade between words is 7 time units
        dot_len = 0.1

        while True:
            print(str("".join(self.message)))
            # Play the waveform out the speakers
            for c in self.message:
                if c == ".":
                    sd.play(waveform_quiet, sps)
                    time.sleep(dot_len)
                    sd.stop()
                elif c == "-":
                    sd.play(waveform_quiet, sps)
                    time.sleep(dot_len * 3)
                    sd.stop()
                elif c in [" ", "\n"]:
                    time.sleep(dot_len * 3)
            time.sleep(dot_len * 7)


if __name__ == "__main__":
    sw = SoundWizard()
    # mw.encode("cq")
    # print(mw.message)
