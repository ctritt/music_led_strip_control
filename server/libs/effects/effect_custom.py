from time import time

import numpy as np
from scipy.ndimage import gaussian_filter1d

from libs.custom_effects import get_effect_definition
from libs.effects.effect import Effect


class EffectCustom(Effect):
    """Render a generated custom effect definition."""

    def __init__(self, device) -> None:
        super().__init__(device)
        self._phase = 0.0
        self._twinkle = np.zeros((3, self.led_count))
        self._scroll = np.zeros((3, self.led_count))
        self._last_beat = 0.0
        self._flash = 0.0

    def run(self):
        effect_id = self._device.device_config["effects"]["last_effect"]
        definition = get_effect_definition(self._config, effect_id)
        if definition is None:
            self.queue_output_array_blocking(np.zeros((3, self.led_count)))
            return

        colors = np.array(definition["colors"], dtype=float)
        speed = float(definition["speed"])
        intensity = float(definition["intensity"])
        density = float(definition["density"])
        width = int(definition["width"])
        reverse = bool(definition["reverse"])
        pattern = definition["pattern"]
        direction = -1 if reverse else 1

        audio_level = 0.0
        beat = False
        if definition.get("audio_reactive") or definition.get("category") == "music":
            audio_level, beat = self._read_audio()

        self._phase = (self._phase + (speed / 80.0) * direction) % max(self.led_count, 1)
        if definition.get("audio_reactive") or definition.get("category") == "music":
            self._flash *= 0.7 + density * 0.25
        output = self._render_pattern(
            pattern,
            colors,
            intensity,
            density,
            width,
            audio_level,
            beat,
            direction,
            speed,
        )
        output = np.clip(output * intensity, 0, 255)
        self.queue_output_array_blocking(output)

    def _read_audio(self) -> tuple[float, bool]:
        """Return a normalized volume level and beat flag from the latest audio frame."""
        audio_data = self.get_audio_data()
        volume = self.get_vol(audio_data)
        mel = self.get_mel(audio_data)
        level = 0.0
        if volume is not None:
            level = float(np.clip(volume * 8.0, 0, 1))
        elif mel is not None:
            level = float(np.clip(np.max(mel), 0, 1))

        beat = False
        if mel is not None:
            self.update_freq_channels(mel[: self.n_fft_bins] if len(mel) >= self.n_fft_bins else mel)
            self.detect_freqs()
            beat = bool(self.current_freq_detects["beat"] or self.current_freq_detects["low"])

        if beat:
            self._last_beat = time()
            self._flash = 1.0
        else:
            self._flash *= 0.82

        if level == 0.0:
            # Keep music effects visible when no microphone audio is available.
            level = 0.25 + 0.15 * np.sin(self._phase / 3.0)
        return level, beat

    def _render_pattern(self, pattern, colors, intensity, density, width, audio_level, beat, direction, speed):
        """Dispatch to the renderer for a generated pattern."""
        renderers = {
            "gradient_scroll": self._gradient_scroll,
            "pulse": self._pulse,
            "chase": self._chase,
            "twinkle": self._twinkle_pattern,
            "wave": self._wave,
            "strobe": self._strobe,
            "breathe": self._breathe,
            "comet": self._comet,
            "spectrum": self._spectrum,
            "bass_pulse": self._bass_pulse,
            "beat_flash": self._beat_flash,
            "vu_meter": self._vu_meter,
            "frequency_scroll": self._frequency_scroll,
            "energy_wave": self._energy_wave,
            "palette_cycle": self._palette_cycle,
            "sparkle_burst": self._sparkle_burst,
            "dual_wave": self._dual_wave,
            "morph": self._morph,
        }
        renderer = renderers.get(pattern, self._gradient_scroll)
        return renderer(colors, intensity, density, width, audio_level, beat, direction, speed)

    def _color_at(self, colors, position):
        """Interpolate a palette color for a normalized position."""
        if len(colors) == 1:
            return colors[0]
        scaled = (position % 1.0) * (len(colors) - 1)
        left = int(np.floor(scaled))
        right = min(left + 1, len(colors) - 1)
        mix = scaled - left
        return colors[left] * (1 - mix) + colors[right] * mix

    def _fill_gradient(self, colors, offset=0.0):
        """Fill the strip with a scrolling palette gradient."""
        output = np.zeros((3, self.led_count))
        for index in range(self.led_count):
            color = self._color_at(colors, (index / max(self.led_count - 1, 1)) + offset)
            output[:, index] = color
        return output

    def _gradient_scroll(self, colors, intensity, density, width, audio_level, beat, direction, speed):
        output = np.zeros((3, self.led_count))
        span = max(width, 1)
        offset = self._phase / max(self.led_count, 1)
        for index in range(self.led_count):
            output[:, index] = self._color_at(colors, (index / span) + offset)
        return output

    def _pulse(self, colors, intensity, density, width, audio_level, beat, direction, speed):
        brightness = 0.25 + 0.75 * (0.5 + 0.5 * np.sin(self._phase / 2.0))
        color = self._color_at(colors, (self._phase / max(self.led_count, 1)) % 1.0)
        return np.tile(color.reshape(3, 1) * brightness, (1, self.led_count))

    def _breathe(self, colors, intensity, density, width, audio_level, beat, direction, speed):
        brightness = 0.15 + 0.85 * (0.5 + 0.5 * np.sin(self._phase / 4.0))
        output = self._fill_gradient(colors, 0)
        return output * brightness

    def _chase(self, colors, intensity, density, width, audio_level, beat, direction, speed):
        output = np.zeros((3, self.led_count))
        head = int(self._phase) % self.led_count
        for offset in range(width):
            index = (head - offset * direction) % self.led_count
            fade = 1 - (offset / max(width, 1))
            output[:, index] = self._color_at(colors, offset / max(width, 1)) * fade
        return output

    def _comet(self, colors, intensity, density, width, audio_level, beat, direction, speed):
        output = self._chase(colors, intensity, density, max(width * 2, 4), audio_level, beat, direction, speed)
        return gaussian_filter1d(output, sigma=1.1, axis=1)

    def _twinkle_pattern(self, colors, intensity, density, width, audio_level, beat, direction, speed):
        self._twinkle *= max(0.7, 0.95 - speed / 400.0)
        sparks = max(1, int(self.led_count * density * 0.08))
        for _ in range(sparks):
            if np.random.rand() <= density:
                index = np.random.randint(0, self.led_count)
                self._twinkle[:, index] = self._color_at(colors, np.random.rand())
        return self._twinkle.copy()

    def _wave(self, colors, intensity, density, width, audio_level, beat, direction, speed):
        output = np.zeros((3, self.led_count))
        for index in range(self.led_count):
            wave = 0.5 + 0.5 * np.sin((index / max(width, 1)) + self._phase / 2.0)
            output[:, index] = self._color_at(colors, index / max(self.led_count - 1, 1)) * wave
        return output

    def _strobe(self, colors, intensity, density, width, audio_level, beat, direction, speed):
        on = int(self._phase) % 2 == 0
        if not on:
            return np.zeros((3, self.led_count))
        color = self._color_at(colors, (int(self._phase) // 2) / 8.0)
        return np.tile(color.reshape(3, 1), (1, self.led_count))

    def _spectrum(self, colors, intensity, density, width, audio_level, beat, direction, speed):
        output = self._fill_gradient(colors, 0)
        lit = int(self.led_count * np.clip(audio_level * (0.4 + density), 0.05, 1))
        output[:, lit:] = 0
        return output

    def _bass_pulse(self, colors, intensity, density, width, audio_level, beat, direction, speed):
        pulse = 0.85 + 0.15 * np.sin(self._phase / 2.0)
        brightness = np.clip((0.15 + audio_level) * pulse, 0, 1)
        color = colors[0] * brightness
        return np.tile(color.reshape(3, 1), (1, self.led_count))

    def _beat_flash(self, colors, intensity, density, width, audio_level, beat, direction, speed):
        base = self._fill_gradient(colors, self._phase / max(self.led_count, 1)) * 0.25
        flash_color = self._color_at(colors, 0.8)
        return base + np.tile(flash_color.reshape(3, 1) * self._flash, (1, self.led_count))

    def _vu_meter(self, colors, intensity, density, width, audio_level, beat, direction, speed):
        output = np.zeros((3, self.led_count))
        lit = int(self.led_count * np.clip(audio_level, 0, 1))
        bar = max(width, 1)
        for index in range(lit):
            output[:, index] = self._color_at(colors, (index % bar) / bar)
        return output

    def _frequency_scroll(self, colors, intensity, density, width, audio_level, beat, direction, speed):
        self._scroll *= 0.72
        steps = max(1, int(speed / 20))
        self._scroll = np.roll(self._scroll, direction * steps, axis=1)
        color = self._color_at(colors, audio_level) * np.clip(audio_level + self._flash, 0, 1)
        insert_at = 0 if direction > 0 else -1
        self._scroll[:, insert_at] = color
        return self._scroll.copy()

    def _energy_wave(self, colors, intensity, density, width, audio_level, beat, direction, speed):
        output = self._wave(colors, intensity, density, width, audio_level, beat, direction, speed)
        return output * np.clip(0.3 + audio_level, 0, 1.2)

    def _palette_cycle(self, colors, intensity, density, width, audio_level, beat, direction, speed):
        color = self._color_at(colors, (self._phase / max(self.led_count, 1)) % 1.0)
        return np.tile(color.reshape(3, 1), (1, self.led_count))

    def _sparkle_burst(self, colors, intensity, density, width, audio_level, beat, direction, speed):
        output = self._twinkle_pattern(colors, intensity, density, width, audio_level, beat, direction, speed)
        if int(self._phase) % max(int(12 - density * 8), 2) == 0:
            center = np.random.randint(0, self.led_count)
            for offset in range(-width, width + 1):
                index = center + offset
                if 0 <= index < self.led_count:
                    output[:, index] = self._color_at(colors, abs(offset) / max(width, 1))
        return output

    def _dual_wave(self, colors, intensity, density, width, audio_level, beat, direction, speed):
        first = self._wave(colors, intensity, density, width, audio_level, beat, direction, speed)
        second = self._wave(colors[::-1], intensity, density, max(width - 1, 1), audio_level, beat, direction, speed)
        return np.clip(first * 0.7 + second * 0.5, 0, 255)

    def _morph(self, colors, intensity, density, width, audio_level, beat, direction, speed):
        blend = 0.5 + 0.5 * np.sin(self._phase / max(width / 2.0, 1.0))
        first = self._fill_gradient(colors, 0)
        second = self._fill_gradient(colors, 0.5)
        return first * (1 - blend) + second * blend
