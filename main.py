import math
import random
import selectors
import time

import evdev
import RPi.GPIO as GPIO
from rpi_ws281x import Color, PixelStrip


LED_PIN = 18
LED_COUNT = 13
LED_BRIGHTNESS = 128
LED_FREQ_HZ = 800000
LED_DMA = 10
LED_INVERT = False
LED_CHANNEL = 0
DEVICE_PATH = '/dev/input/event1'
STATUS_PIN = 5
FRAME_DELAY = 0.05  # 20fps


strip = PixelStrip(LED_COUNT, LED_PIN, LED_FREQ_HZ, LED_DMA, LED_INVERT, LED_BRIGHTNESS, LED_CHANNEL)
strip.begin()

GPIO.setmode(GPIO.BCM)
GPIO.setup(STATUS_PIN, GPIO.OUT, initial=GPIO.LOW)

device = evdev.InputDevice(DEVICE_PATH)
device.grab()


def blank():
    for i in range(LED_COUNT):
        strip.setPixelColor(i, Color(0, 0, 0))
    strip.show()


def wheel(pos):
    pos = pos % 256
    if pos < 85:
        return Color(pos * 3, 255 - pos * 3, 0)
    elif pos < 170:
        pos -= 85
        return Color(255 - pos * 3, 0, pos * 3)
    else:
        pos -= 170
        return Color(0, pos * 3, 255 - pos * 3)


def scale_color(color, brightness):
    r = int(((color >> 16) & 0xFF) * brightness)
    g = int(((color >> 8) & 0xFF) * brightness)
    b = int((color & 0xFF) * brightness)
    return Color(r, g, b)


# --- Red patterns ---

def pattern_red_chase(step):
    for i in range(LED_COUNT):
        trail = (step - i) % LED_COUNT
        if trail == 0:
            strip.setPixelColor(i, Color(255, 0, 0))
        elif trail == 1:
            strip.setPixelColor(i, Color(80, 0, 0))
        elif trail == 2:
            strip.setPixelColor(i, Color(25, 0, 0))
        else:
            strip.setPixelColor(i, Color(0, 0, 0))
    strip.show()


def pattern_red_breathe(step):
    brightness = (math.sin(step * 0.1) + 1) / 2
    c = Color(int(255 * brightness), 0, 0)
    for i in range(LED_COUNT):
        strip.setPixelColor(i, c)
    strip.show()


def pattern_red_flash(step):
    c = Color(255, 0, 0) if (step // 4) % 2 == 0 else Color(0, 0, 0)
    for i in range(LED_COUNT):
        strip.setPixelColor(i, c)
    strip.show()


# --- Yellow patterns ---

def pattern_yellow_breathe(step):
    brightness = (math.sin(step * 0.08) + 1) / 2
    c = Color(int(255 * brightness), int(120 * brightness), 0)
    for i in range(LED_COUNT):
        strip.setPixelColor(i, c)
    strip.show()


def pattern_yellow_chase(step):
    for i in range(LED_COUNT):
        trail = (step - i) % LED_COUNT
        if trail == 0:
            strip.setPixelColor(i, Color(255, 140, 0))
        elif trail == 1:
            strip.setPixelColor(i, Color(100, 55, 0))
        elif trail == 2:
            strip.setPixelColor(i, Color(35, 18, 0))
        else:
            strip.setPixelColor(i, Color(0, 0, 0))
    strip.show()


def pattern_yellow_sparkle(step):
    for i in range(LED_COUNT):
        if random.random() < 0.12:
            strip.setPixelColor(i, Color(255, 210, 0))
        else:
            strip.setPixelColor(i, Color(70, 35, 0))
    strip.show()


# --- Rainbow patterns ---

def pattern_rainbow_cycle(step):
    for i in range(LED_COUNT):
        pos = (i * 256 // LED_COUNT + step * 3) % 256
        strip.setPixelColor(i, wheel(pos))
    strip.show()


def pattern_rainbow_chase(step):
    comet_color = wheel((step * 6) % 256)
    for i in range(LED_COUNT):
        trail = (step - i) % LED_COUNT
        if trail < 6:
            strip.setPixelColor(i, scale_color(comet_color, (6 - trail) / 6))
        else:
            strip.setPixelColor(i, Color(0, 0, 0))
    strip.show()


def pattern_rainbow_party(step):
    # Each LED spins through hue at its own rate — pure chaos
    for i in range(LED_COUNT):
        pos = (step * (2 + i % 7) + i * 30) % 256
        strip.setPixelColor(i, wheel(pos))
    strip.show()


# --- Dispatch ---

PATTERNS = {
    'KEY_KP0': lambda s: blank(),
    'KEY_KP1': pattern_red_chase,
    'KEY_KP2': pattern_red_breathe,
    'KEY_KP3': pattern_red_flash,
    'KEY_KP4': pattern_yellow_breathe,
    'KEY_KP5': pattern_yellow_chase,
    'KEY_KP6': pattern_yellow_sparkle,
    'KEY_KP7': pattern_rainbow_cycle,
    'KEY_KP8': pattern_rainbow_chase,
    'KEY_KP9': pattern_rainbow_party,
}

sel = selectors.DefaultSelector()
sel.register(device, selectors.EVENT_READ)

current_pattern = lambda s: blank()
step = 0
blank()

try:
    while True:
        for key, _ in sel.select(timeout=0):
            for event in key.fileobj.read():
                if event.type == evdev.ecodes.EV_KEY:
                    ke = evdev.categorize(event)
                    if ke.keystate == evdev.KeyEvent.key_down:
                        keycode = ke.keycode if isinstance(ke.keycode, str) else ke.keycode[0]
                        if keycode in PATTERNS:
                            current_pattern = PATTERNS[keycode]
                            step = 0
                            GPIO.output(STATUS_PIN, GPIO.LOW if keycode == 'KEY_KP0' else GPIO.HIGH)

        current_pattern(step)
        step += 1
        time.sleep(FRAME_DELAY)
finally:
    blank()
    GPIO.output(STATUS_PIN, GPIO.LOW)
    GPIO.cleanup()
    device.ungrab()
