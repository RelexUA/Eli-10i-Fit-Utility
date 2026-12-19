<img width="394" height="556" alt="image" src="https://github.com/user-attachments/assets/977fb8c6-fb52-4955-8ba6-c8abb41d8944" />

<img width="196" height="131" alt="image" src="https://github.com/user-attachments/assets/b3275373-eba3-4561-ab21-3c0ebb9e5f15" />

# Eli 10i Fit Utility

[Русский](README.ru.md)

Unofficial Windows app for Baseus Eli 10i Fit earbuds. Windows shows them as always 100%; this app reads the real levels.

## Features

- Battery level of the left earbud, right earbud and charging case
- Choose how often the battery is checked: every 1, 5 or 15 minutes, or on demand
- A small spinner shows while the battery is being checked and disappears when the levels arrive
- Low latency mode switch
- Keep awake: plays inaudible silence so Windows does not put the earbuds to sleep (no more clicks and cut-off sounds after a pause)
- Auto-fix audio (experimental): if Windows leaves the earbuds connected but silent, the app reconnects only the audio service; also available manually as "Fix audio" in the tray menu
- Volume sound (off by default): a short click on every Windows volume step; the tone rises with the volume, so you can hear the level without playing music; the click loudness (Quiet / Medium / Loud) is set with the button on the card
- Find earbud (plays a sound)
- Tray icon with its own menu showing the battery and low latency mode, in light or dark theme to match Windows; the menu shows the same spinner and updates the numbers while it is open
- Start with Windows (starts hidden in the tray)
- Russian and English interface

## Install

Download `Eli_10i_Fit_Utility_Setup.exe` from Releases and run it.

The installer is unsigned, so Windows SmartScreen may show a warning.

## Usage

Connect the earbuds to your PC via Bluetooth and close the Baseus app on your phone.

Closing the window hides the app to the tray. To quit, use "Quit" in the tray menu.

## Notes

- The earbuds report their own battery in steps of 10% (100, 90, 80...), the case reports exact values. This is a limit of the earbuds, not of the app.
- The battery is requested over Bluetooth LE. On some PCs this can briefly interrupt audio while music is playing. If you notice it, choose a longer interval or "On demand" (the battery is then read only on connect, when the window or tray menu is opened, and when you click the battery card).
- With Keep awake on, silence is played to the default Windows output device, so the earbuds never go to sleep on their own. Turn it off if you prefer them to save battery.
- Auto-fix audio checks the default output every few seconds while the earbuds are connected and tries at most 3 times per connection. It is a workaround for a Windows Bluetooth bug and can be turned off in the window.
- Volume sound reads the system volume of the default output device and works with any device, not only the earbuds. The click gets quieter at high volume on purpose, to stay comfortable.

## Build from source

1. Install Python.
2. Run `build.bat`.
3. Compile `inno_setup_script.iss` with Inno Setup.

## Disclaimer

Not affiliated with or endorsed by Baseus. Tested only with Eli 10i Fit. Use at your own risk.

## Credits

Created with the help of Gemini and Claude.

## License

[MIT](LICENSE) © 2026 RelexUA
