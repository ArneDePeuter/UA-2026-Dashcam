from dataclasses import dataclass
import numpy as np


@dataclass
class Frame:
    image: np.ndarray
    capture_time: float
    sequence_number: int
