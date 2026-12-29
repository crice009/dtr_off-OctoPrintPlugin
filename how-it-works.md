# How it works

This is how I found out why OctoPrint couldn't talk to my MP Mini Delta V2, and how the plugin fixes it. I worked through it with help from Claude, Anthropic's AI model.

I am a high school teacher, who teaches Python classes. 
But I didn't know about the DTR part of the USB protocol until this. So yes: it is AI code, but I learned and it is an incredibly short script that can hopefully help others. 

## The symptom

I connected the printer to a Raspberry Pi 3B+ by USB. The Pi recognized it straight away:

```
usb 1-1.1.2: New USB device found, idVendor=1a86, idProduct=7523, bcdDevice= 2.64
ch341 1-1.1.2:1.0: ch341-uart converter detected
usb 1-1.1.2: ch341-uart converter now attached to ttyUSB0
```

OctoPrint opened the port without an error, but the printer never sent anything back:

```
Connecting to port /dev/ttyUSB0, baudrate 115200
>>> N0 M110 N0*125
No answer from the printer within the connection timeout, trying another hello
>>> N0 M110 N0*125
There was a timeout while trying to connect to the printer
```

Auto-detection tried seven baud rates, from 9600 to 250000, and I tried 1000000 by hand. None got a reply.

## What it wasn't

- **Permissions:** my user was in the `dialout` group, and OctoPrint reported the port as open.
- **Baud rate alone:** a wrong speed usually produces garbled characters. This was complete silence.
- **Known-good USB cable:** I tested the cable itself on an Adafrfuit Feather. Also, it showed up in the Raspbian OS.

## The usual advice

Other V2 owners had reported the same thing on the [OctoPrint forum](https://community.octoprint.org/t/monoprice-mini-delta-v2/36858) and elsewhere. The fix they gave was to compile a replacement CH340 driver for the Pi.

One detail didn't fit a simple driver fault. According to those reports, some programs could talk to the printer and others couldn't, even on Windows. That suggested the difference was in how each program opened the port.

## The theory

A serial port has more than transmit and receive lines. It also has control signals, including two called **DTR** (Data Terminal Ready) and **RTS** (Request To Send). Many microcontroller boards use them to reset the processor, so that a computer can restart the board before loading new firmware.

On most of those boards, DTR causes a brief reset and the board then starts normally. If this printer stayed in reset for as long as DTR was on, it would look exactly like what I saw: a port that opens, and a printer that never speaks.

## The test

The script below opens the port with each combination of DTR and RTS, at two baud rates. It listens for five seconds, then asks for the firmware version with `M115`, which doesn't move or heat anything.

Disconnect OctoPrint before running it, and don't run it during a print, because it restarts the printer.

```python
import serial, time
for baud in (115200, 1000000):
    for dtr in (False, True):
        for rts in (False, True):
            s = serial.Serial()
            s.port = '/dev/ttyUSB0'
            s.baudrate = baud
            s.timeout = 0.2
            s.dtr = dtr
            s.rts = rts
            s.open()
            data = b''
            end = time.time() + 10
            ask = time.time() + 5
            while time.time() < end:
                if time.time() > ask:
                    s.write(b'\nM115\n')
                    ask += 2
                data += s.read(500)
            s.close()
            print(baud, 'DTR', dtr, 'RTS', rts, '->', data[:300] or 'nothing', flush=True)
```

On OctoPi, save it as `porttest.py` and run it with OctoPrint's own Python, which already has the serial library:

```
~/oprint/bin/python porttest.py
```

## The result

| Baud rate | DTR | RTS | Reply |
|---|---|---|---|
| 115200 | off | off | Startup text and firmware version |
| 115200 | off | on | Startup text and firmware version |
| 115200 | **on** | off | Nothing |
| 115200 | **on** | on | Nothing |
| 1000000 | off | off | Garbled |
| 1000000 | off | on | Garbled |
| 1000000 | **on** | off | Nothing |
| 1000000 | **on** | on | Nothing |

This answers three questions:

1. **DTR decides whether the printer talks.** Every run with DTR off got data, and every run with DTR on got silence.
2. **RTS makes no difference.** The outcome was the same with it on or off.
3. **The baud rate is 115200.** The higher speed only gave garbled characters.

The Pi's built-in driver was used for every run, so on this system the driver didn't need replacing. I haven't tested why a replacement driver helped other people. It may handle DTR differently.

I also haven't traced the printer's circuit board. That DTR holds the processor in reset is my conclusion from the silence, and from seeing the printer's screen restart during the test.

## Why OctoPrint triggers it

OctoPrint opens the port with a Python library called pySerial, which turns DTR on by default. The setting that OctoPrint prints in its log, `dsrdtr=False`, is easy to misread. It means that automatic DSR/DTR flow control is off, not that the DTR signal is off.

I looked for an existing plugin and didn't find one. The closest is Malyan/Monoprice Connection Fix, which opens the port twice with different parity settings. That works around a different fault, and it doesn't change DTR.

## The plugin

OctoPrint lets a plugin take over opening the serial port, through a hook called `octoprint.comm.transport.serial.factory`. A plugin can return an open port, or return `None` to let OctoPrint carry on as normal. The plugin uses that hook and does very little else.

**It leaves some ports alone.** If no port has been chosen, or it's OctoPrint's virtual test printer, the plugin steps aside:

```python
if not port or str(port) in ("AUTO", "VIRTUAL"):
    return None
```

**It sets the signals before opening the port.** This is the actual fix:

```python
s = serial.Serial()
s.port = str(port)
s.baudrate = int(baudrate)
s.timeout = timeout
s.write_timeout = 0
s.exclusive = True
s.dtr = False
s.rts = False
s.open()
```

The order matters. Creating `serial.Serial()` without a port doesn't open anything, so DTR can be set to off first. Passing the port in at the start would open it immediately with DTR on.

`dtr = False` is the line that matters. RTS made no difference in the test, and it's off only so that both signals are in a known state. `exclusive` stops another program from using the port at the same time.

**It wraps the port the way OctoPrint does:**

```python
return BufferedReadlineWrapper(s)
```

This is OctoPrint's own helper for reading lines efficiently. It's in a different place in OctoPrint 1.x and 2.x, so the plugin tries both:

```python
try:  # OctoPrint 2.x
    from octoprint.plugins.serial_connector.serial_comm import BufferedReadlineWrapper
except ImportError:  # OctoPrint 1.x
    from octoprint.util.comm import BufferedReadlineWrapper
```

If a future OctoPrint version moves it again, this import is the first place to look.

**It registers the hook:**

```python
__plugin_hooks__ = {
    "octoprint.comm.transport.serial.factory": __plugin_implementation__.serial_factory
}
```

## After the fix

With the plugin installed, the printer answered:

```
<<< start
<<< echo:PowerUp
<<< Marlin 1.1.5
Changing monitoring state from "Connecting" to "Operational"
>>> N1 M115*39
<<< FIRMWARE_NAME:Marlin FIRMWARE_VERSION:1.1.5 HARDWARE_VERSION:R83 MACHINE_TYPE:MiniDeltaV2 EXTRUDER_COUNT:1
```

## Why it still restarts once

The startup text in that log shows that the printer restarts when OctoPrint connects. The most likely reason is that Linux turns DTR on for a moment as it opens the port, before pySerial can turn it off. The printer resets, then starts normally because DTR doesn't stay on.

That's harmless when the printer is idle. It would end a print running from the microSD card, so don't connect during one.
