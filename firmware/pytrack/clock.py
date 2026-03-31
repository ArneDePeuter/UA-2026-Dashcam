from machine import RTC
import time
from led import Led


class Clock:
    def __init__(self, host_ip):
        self.host_ip = host_ip
        self.rtc = None

    def sync_time(self):
        print("Synchronizing time with NTP server...")
        Led.set(Led.BLUE)
        self.rtc = RTC()
        self.rtc.ntp_sync(self.host_ip)

        while not self.rtc.synced():
            time.sleep(1)
        print("Time synchronized:", self.rtc.now())
        Led.set(Led.GREEN)

    def now(self):
        dt = self.rtc.now()
        year = dt[0]
        month = dt[1]
        day = dt[2]
        hour = dt[3]
        minute = dt[4]
        second = dt[5]
        subseconds = dt[6]

        ms = subseconds // 1000

        epoch_s = time.mktime((year, month, day, hour, minute, second, 0, 0))
        return (epoch_s * 1000) + ms
