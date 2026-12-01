import calendar
import datetime
import pathlib
import sys
out = pathlib.Path(sys.argv[1])
epoch = datetime.datetime(1970, 1, 1)
with out.open('w') as f:
    for year in range(1, 10000):
        for month in range(1, 13):
            for day, h, m, s, ms in ((1, 0, 0, 0, 0), (calendar.monthrange(year, month)[1], 23, 59, 59, 999)):
                value = datetime.datetime(year, month, day, h, m, s, ms * 1000)
                delta = value - epoch
                total = (delta.days * 86400 + delta.seconds) * 1000 + delta.microseconds // 1000
                f.write(f'{year:04}-{month:02}-{day:02}T{h:02}:{m:02}:{s:02}.{ms:03}Z\t{total}\n')
