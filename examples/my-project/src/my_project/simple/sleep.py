import time
from typing import List


def process_items(items: List[int]) -> int:
    time.sleep(3)
    res = sum(items)
    if res > 100:
        return res * 2
    else:
        return res