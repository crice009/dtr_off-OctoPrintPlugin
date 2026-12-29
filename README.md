# DTR Off: OctoPrint plugin for the MP Mini Delta V2

Lets OctoPrint connect over USB to the Monoprice MP Mini Delta V2 (P/N 21666, made by WEEDO) without replacing the Raspberry Pi's CH340 driver.

The printer is held in reset for as long as the serial port's DTR signal is on, and OctoPrint turns DTR on when it connects. This plugin opens the port with DTR and RTS off.

> [!NOTE]  
> AI was used to create this plugin. 
> For how the fault was found and how the code works, see [how-it-works.md](how-it-works.md).

## Do you have this problem?

You probably do if all of these are true:

- The Pi detects the printer, and `/dev/ttyUSB0` exists.
- OctoPrint opens the port, but the printer never replies at any baud rate.
- The terminal shows repeated lines like these, with no `<<<` lines between them:

```
>>> N0 M110 N0*125
No answer from the printer within the connection timeout, trying another hello
>>> N0 M110 N0*125
There was a timeout while trying to connect to the printer
```

The printer's screen may also restart when you click **Connect**.

If `/dev/ttyUSB0` doesn't exist, you have a different problem, and this plugin won't help.

## Install

1. Download [`dtr_off.py`](dtr_off.py).
2. You realy should read the Python: it is short (<50 lines), and fairly readable.
3. In OctoPrint, open **Settings > Plugin Manager > Get More** and upload it under **from an uploaded file**.
4. Restart OctoPrint when it asks.
5. If the Malyan/Monoprice Connection Fix plugin is installed, disable it. Both plugins replace the way OctoPrint opens the port, and only one can be used at a time.

You can also copy `dtr_off.py` to `~/.octoprint/plugins/` and restart OctoPrint.

## Connect

| Setting | Value |
|---|---|
| Serial port | `/dev/ttyUSB0` |
| Baud rate | `115200` |
| Auto-connect | Off |

Choose the port and baud rate yourself instead of leaving them on AUTO.

It worked if the state changes to **Operational** and the terminal shows `MACHINE_TYPE:MiniDeltaV2`.

## Before you use it

- **The printer still restarts once when you connect.** Never connect while it is printing from its microSD card, because that will end the print.
- **It affects every serial printer on the same OctoPrint install.** There is no per-printer setting.
- **Some of OctoPrint's serial options are bypassed:** the parity workaround, low latency mode and the option to turn off exclusive access.
- **It doesn't update itself.** To update, download the new file and install it again.

## Tested with

| | |
|---|---|
| Printer | MP Mini Delta V2, firmware Marlin 1.1.5, hardware R83 |
| Computer | Raspberry Pi 3B+ |
| System | Raspbian 12 (bookworm), kernel 6.6.51, built-in `ch341` driver |
| Result | Connects, identifies itself and reports temperatures |

The plugin also loads and connects to a simulated printer in OctoPrint 2.0.3 and 1.11.8.

If you try it on another setup, please open an issue and say whether it worked. Include your OctoPrint version, the output of `uname -a`, and the terminal log.

## Uninstall

Remove it in Plugin Manager, or delete `~/.octoprint/plugins/dtr_off.py`, then restart OctoPrint.

## Credits

The fault was diagnosed on a real printer. The plugin and these documents were written with help from Claude, Anthropic's AI model.

This project is not affiliated with Monoprice, WEEDO or OctoPrint.
