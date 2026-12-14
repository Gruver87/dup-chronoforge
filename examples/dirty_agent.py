"""Intentionally dirty — chronoforge lint must flag these calls."""

import random
import time
import uuid


def bad() -> str:
    time.time()
    random.random()
    return str(uuid.uuid4())
