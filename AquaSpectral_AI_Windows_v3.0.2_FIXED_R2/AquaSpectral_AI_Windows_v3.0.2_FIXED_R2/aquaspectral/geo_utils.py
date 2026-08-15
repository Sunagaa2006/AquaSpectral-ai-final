from __future__ import annotations

from dataclasses import dataclass, asdict
import math


@dataclass(frozen=True)
class CoordinateDisplay:
    latitude_decimal: float
    longitude_decimal: float
    latitude_dms: str
    longitude_dms: str
    latitude_hemisphere: str
    longitude_hemisphere: str
    altitude_m: float

    def to_dict(self) -> dict:
        return asdict(self)


def _dms(value: float, positive: str, negative: str) -> str:
    hemi = positive if value >= 0 else negative
    a = abs(float(value))
    deg = int(a)
    minutes_full = (a - deg) * 60.0
    minute = int(minutes_full)
    sec = (minutes_full - minute) * 60.0
    return f'{deg}° {minute:02d}′ {sec:05.2f}″ {hemi}'


def coordinate_display(lat: float, lon: float, altitude_m: float = 0.0) -> CoordinateDisplay:
    if not (-90 <= float(lat) <= 90):
        raise ValueError('Latitude must be between -90 and +90 degrees.')
    if not (-180 <= float(lon) <= 180):
        raise ValueError('Longitude must be between -180 and +180 degrees.')
    return CoordinateDisplay(
        latitude_decimal=float(lat),
        longitude_decimal=float(lon),
        latitude_dms=_dms(lat, 'N', 'S'),
        longitude_dms=_dms(lon, 'E', 'W'),
        latitude_hemisphere='North' if lat >= 0 else 'South',
        longitude_hemisphere='East' if lon >= 0 else 'West',
        altitude_m=float(altitude_m),
    )


def decimal_from_direction(value: float, direction: str, axis: str) -> float:
    direction = str(direction).strip().upper()
    v = abs(float(value))
    if axis.lower().startswith('lat'):
        if direction not in {'N', 'S'}:
            raise ValueError('Latitude direction must be N or S.')
        return v if direction == 'N' else -v
    if direction not in {'E', 'W'}:
        raise ValueError('Longitude direction must be E or W.')
    return v if direction == 'E' else -v
