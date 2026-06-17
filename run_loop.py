# гоняет parser.py по кругу
import os
import time

from parser import main

mins = int(os.getenv("INTERVAL_MIN", "30"))
print(f"канал каждые {mins} мин, ctrl+c чтобы остановить")

while True:
    main()
    time.sleep(mins * 60)
