import serial

import octoprint.plugin

try:  # OctoPrint 2.x
    from octoprint.plugins.serial_connector.serial_comm import BufferedReadlineWrapper
except ImportError:  # OctoPrint 1.x
    from octoprint.util.comm import BufferedReadlineWrapper


class DtrOffPlugin(octoprint.plugin.OctoPrintPlugin):
    """Opens the serial port with DTR and RTS off.

    The MP Mini Delta V2 is held in reset for as long as DTR is on.
    So this plugin sets up a USB serial connection without DTR and RTS.
    """

    def serial_factory(self, comm, port, baudrate, timeout, *args, **kwargs):
        if not port or str(port) in ("AUTO", "VIRTUAL"):
            return None
        s = serial.Serial()
        s.port = str(port)
        s.baudrate = int(baudrate)
        s.timeout = timeout
        s.write_timeout = 0
        s.exclusive = True
        s.dtr = False
        s.rts = False
        s.open()
        self._logger.info("Opened %s at %s with DTR and RTS off", port, baudrate)
        return BufferedReadlineWrapper(s)


__plugin_name__ = "DTR Off (MP Mini Delta V2)"
__plugin_version__ = "1.0.0"
__plugin_description__ = "Opens the serial port with DTR and RTS off"
__plugin_pythoncompat__ = ">=3.7,<4"


def __plugin_load__():
    global __plugin_implementation__, __plugin_hooks__
    __plugin_implementation__ = DtrOffPlugin()
    __plugin_hooks__ = {
        "octoprint.comm.transport.serial.factory": __plugin_implementation__.serial_factory
    }
