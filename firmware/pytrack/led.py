import pycom


class Led:
    RED = 0xff0000
    GREEN = 0x00ff00
    ORANGE = 0xffa500
    BLUE = 0x0000ff

    @staticmethod
    def set(color):
        pycom.rgbled(color)
