import ast
import json
import time

import numpy as np
import sounddevice as sd

SAMPLES_PER_SECOND = 44100
SAMPLES_PER_SECOND = 44100
FREQUENCY_IN_HZ = 700  # The tone of the Morse code
SIGNAL_STRENGTH = 0.6  # Weak signal = High noise
MAX_NOISE_AMPLITUDE = 0.5
NOISE_AMPLITUDE = MAX_NOISE_AMPLITUDE * (1.0 - SIGNAL_STRENGTH)


UNIT_DURATION = 0.1  # Duration of 1 timing unit (e.g., a dit) in seconds


# Element durations in seconds
DIT_DURATION = UNIT_DURATION
DAH_DURATION = UNIT_DURATION * 3
ELEMENT_PAUSE_DURATION = UNIT_DURATION / 2  # Pause between dits/dahs within a character
CHARACTER_PAUSE_DURATION = (
    UNIT_DURATION * 3
)  # Pause between characters ('A' and the next char)


class MorseWizard(object):
    """Communications monitoring station.
    Current listening channel (GHz) displayed in prompt.
    enter 'help' for list of capabilities."""

    def __init__(self):
        self.name = "MorseWizard"
        self.md = self.make_dict()
        self.message = []
        self.channels = {}
        self.make_channels()

        self.current_channel = 2
        self.cmds = {}
        self.init_cmds()
        # print(self.cmds)

    def init_cmds(self):
        self.cmds = {}
        for method in dir(self):
            if method.startswith("cmd_"):
                command = method[4:]
                m = getattr(self, method)
                self.cmds[command] = m

    def make_dict(self):
        mdict = {}
        with open("morse.json") as fp:
            mdict = json.load(fp)
            return mdict

    def encode(self, text):
        out = ""
        for c in text:
            if c.upper() in self.md.keys():
                out += self.md[c.upper()] + " "
            if c in [" ", "\n"]:
                out += " " + c
        self.message = []
        for c in out:
            self.message.append(c)
        return out

    def play_message(self, message):
        # Samples per second
        sps = 44100

        # Frequency / pitch
        freq_hz = 600.0

        # Duration
        duration_s = 5

        # Attenuation so the sound is reasonable
        atten = 0.3

        signal_strength = 0.5
        noise_amplitude = 0.3 * (1 - signal_strength)

        noise_waveform = np.random.normal(
            loc=0.0, scale=noise_amplitude, size=duration_s * sps
        )

        # NumpPy magic to calculate the waveform
        each_sample_number = np.arange(duration_s * sps)
        waveform = np.sin(2 * np.pi * each_sample_number * freq_hz / sps)
        waveform_quiet = waveform * atten
        final_waveform = noise_waveform + waveform_quiet
        waveform_quiet = final_waveform
        waveform_quiet = np.clip(final_waveform, -1.0, 1.0)

        dot_len = 0.1

        encoded = self.encode(message)

        for c in encoded:
            print(c, end="", flush=True)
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
        print()

    def play_sound_test(self):
        # Samples per second
        sps = 44100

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

        # dot_len is a "time unit"
        # dots are 1 time unit
        # dashes are 3 time units
        # space between letters is 3 time units
        # spade between words is 7 time units
        dot_len = 0.1

        while True:
            # print(str("".join(self.message)))
            # Play the waveform out the speakers
            for c in self.message:
                print(c, end="", flush=True)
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
            print()
            time.sleep(dot_len * 7)

    def cmd_list(self, args=None):
        """listen nearby transmitting frequencies"""
        rstr = ""
        for k, v in self.channels.items():
            rstr += str(k) + "(" + str(v[0]) + "): transmitting\n"
        return rstr

    def cmd_channel(self, new_channel=2):
        """switch channel"""
        try:
            self.current_channel = int(new_channel)
        except:
            print(f"invalid channel '{new_channel}' defaulting to 2GHz")
            self.current_channel = 2
        print(
            f"channel switched {self.current_channel} ({self.channels[self.current_channel][0]})"
        )
        return ""

    def cmd_listen(self):
        """listen to current frequency"""
        if self.current_channel in self.channels.keys():
            self.play_message(self.channels[self.current_channel][1])
        else:
            print(f"No comms at {self.current_channel} GHz")
        return ""

    def cmd_help(self, arg=None):
        # TODO Simple service help
        """Print the help dialogue for this service"""

        human_string = ""

        human_string += "-" * 40 + "\n"
        human_string += self.__class__.__name__ + "\n"
        human_string += self.__class__.__doc__ + "\n"
        human_string += "-" * 40 + "\n"

        for cmd, boundmeth in self.cmds.items():
            # robot_string += " " + cmd
            if boundmeth.__doc__ is not None:
                human_string += cmd + ": " + boundmeth.__doc__ + "\n"
            else:
                human_string += cmd + "\n"
        # print("HERE")
        # print(human_string)
        return human_string

    def interaction_loop(self):
        while True:
            cname = self.channels[self.current_channel][0]
            prompt = f"{self.current_channel}GHz({cname})>"

            cmd = input(prompt)
            print(self.parse_command(cmd))

    def parse_command(self, cmd_string):
        """Accepts a string, tokenizes, and matches to a command, passing args.

        :param cmd_string: Command received as a string.
        """
        if cmd_string.strip() == "":
            return ""
        try:
            args = cmd_string.strip().split(" ")
            command = args[0]
            args.pop(0)

            evaled = []
            for arg in args:
                try:
                    evaled.append(ast.literal_eval(arg))
                except Exception as ie:
                    evaled.append(str(arg))
            # print("evaled successfully")
            if command.lower() in self.cmds.keys():
                r = self.cmds[command.lower()](*args)
                return r
            else:
                raise KeyError('Command "' + command + '" not found.')
        except Exception as e:
            print(e)
            return e

    def generate_element_waveform(
        self, duration: float, tone_present: bool
    ) -> np.ndarray:
        attenuation = 0.4
        num_samples = int(duration * SAMPLES_PER_SECOND)
        each_sample_number = np.arange(num_samples)

        if tone_present:
            tone_waveform = np.sin(
                2 * np.pi * each_sample_number * FREQUENCY_IN_HZ / 44100
            )
            tone_waveform *= attenuation * (SIGNAL_STRENGTH) ** 2

        else:
            tone_waveform = np.zeros(num_samples)
        noise_waveform = np.random.normal(
            loc=0.0, scale=NOISE_AMPLITUDE, size=num_samples
        )
        noise_waveform *= attenuation * (1 - SIGNAL_STRENGTH) ** 2
        # print(NOISE_AMPLITUDE, duration)
        """
        noise_waveform = np.random.normal(
            loc=0.0, scale=NOISE_AMPLITUDE, size=duration * 44100
        )
        """

        # fade mitigates pop/click from random noise generation jumping voltages
        FADE_SAMPLES = int(SAMPLES_PER_SECOND * 0.005)
        fade_in = np.linspace(0.0, 1.0, FADE_SAMPLES)
        fade_out = np.linspace(1.0, 0.0, FADE_SAMPLES)

        middle_samples = num_samples - 2 * FADE_SAMPLES
        if middle_samples > 0:
            # print("HERE")
            envelope = np.concatenate([fade_in, np.ones(middle_samples), fade_out])
            tone_waveform *= envelope
            noise_waveform *= envelope

        final_waveform = tone_waveform + noise_waveform
        # final_waveform *= 0.3
        # print(f"generated {duration} {tone_present}")
        # return final_waveform
        return np.clip(final_waveform, -1.0, 1.0)

    def make_element_waveform(self, c=" "):
        if c == ".":
            return self.generate_element_waveform(DIT_DURATION, tone_present=True)
        if c == "-":
            return self.generate_element_waveform(DAH_DURATION, tone_present=True)
        elif c == " ":
            return self.generate_element_waveform(
                CHARACTER_PAUSE_DURATION, tone_present=False
            )

    def message_waveform_generation(self, message="... --- ..."):
        """
        dit_w = self.generate_element_waveform(DIT_DURATION, tone_present=True)
        e_pause_w = self.generate_element_waveform(
            ELEMENT_PAUSE_DURATION, tone_present=False
        )
        dah_w = self.generate_element_waveform(DAH_DURATION, tone_present=True)
        c_pause_w = self.generate_element_waveform(
            CHARACTER_PAUSE_DURATION, tone_present=False
        )
        """

        message_array = []
        for c in message:
            message_array.append(self.make_element_waveform(c))
            if c == ".":
                # message_array.append(dit_w)
                message_array.append(
                    self.generate_element_waveform(
                        ELEMENT_PAUSE_DURATION, tone_present=False
                    )
                )
            elif c == "-":
                # message_array.append(dah_w)
                message_array.append(
                    self.generate_element_waveform(
                        ELEMENT_PAUSE_DURATION, tone_present=False
                    )
                )
                # elif c == " ":
                # message_array.append(c_pause_w)
        full_message_waveform = np.concatenate(message_array)
        sd.play(full_message_waveform)
        sd.wait()

    def make_channels(self):
        self.channels = {}
        self.channels[2] = ["S-band", "sos sos sos"]
        self.channels[8] = ["X-band", "asdf"]
        self.channels[32] = ["Ka-band", "test"]

    def dump_channels(self):
        with open("channels.json", "w+") as fp:
            json.dump(self.channels, fp, indent=4)


if __name__ == "__main__":
    mw = MorseWizard()
    # mw.dump_channels()
    # mw.encode("alpha")
    # mw.play_message("cq cq cq")
    # mw.play_sound_test()
    # mw.interaction_loop()
    mw.message_waveform_generation()
