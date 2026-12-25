from pump_logic import decide

def test_dry_field_starts_pump():   assert decide(0, False)[0] is True
def test_keeps_running_midway():    assert decide(10, True)[0] is True
def test_stays_off_midway():        assert decide(10, False)[0] is False
def test_stops_when_full():         assert decide(20, True)[0] is False
def test_flowering_keeps_flooded(): assert decide(16, False, flowering=True)[0] is True
def test_heavy_rain():              assert decide(26, False) == (False, True, True)
def test_manual_override():         assert decide(0, False, manual=False)[0] is False
