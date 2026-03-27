from dataclasses import dataclass
import numpy as np
from datetime import datetime


@dataclass
class Frame:
    image: np.ndarray
    capture_time: datetime
