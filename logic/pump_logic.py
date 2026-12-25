"""Reference model of the farm's watering rules (not run by Packet Tracer).
level = water height in the field tube in cm: 0 is 15 cm below the soil, 15 is the soil surface."""
LOW, FLOWER_LOW, FULL, FLOOD = 1, 17, 20, 25

def decide(level, pump_on, flowering=False, manual=None):
    """Return (pump_on, drain_open, siren_on). manual=True/False overrides the pump."""
    drain = level > FULL
    siren = level >= FLOOD
    if manual is not None:
        return manual, drain, siren
    low = FLOWER_LOW if flowering else LOW
    if level < low:
        pump_on = True
    elif level >= FULL:
        pump_on = False
    return pump_on, drain, siren
