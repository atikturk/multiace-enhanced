
"""Connection Recovery regression tests; no physical printer needed."""
from types import SimpleNamespace

import pytest

from .test_remember_filament import _ace_modules


def engine():
    ace, _ = _ace_modules()
    return ace.MultiAce


@pytest.mark.parametrize("connected,reconnecting,feeding,remember,expected", [
    (False, False, False, False, False),
    (True, True, False, False, False),
    (True, False, True, False, False),
    (True, False, False, True, False),
    (True, False, False, False, True),
])
def test_spool_binding_release_guards(
        connected, reconnecting, feeding, remember, expected):
    fake = SimpleNamespace(
        _connected_per_ace={0: connected},
        _reconnecting_per_ace={0: reconnecting},
        _remember_filament=remember,
        _slot_still_feeds_filament=lambda ace, slot: feeding,
    )
    actual = engine()._empty_slot_releases_spool(fake, 0, 1)
    assert actual is expected


class RecoveryFixture:
    def __init__(self, connected=True, reconnecting=False,
                 swap=False, sensor_present=False, sensor_exists=True):
        self._connected_per_ace = {0: connected}
        self._reconnecting_per_ace = {0: reconnecting}
        self._swap_in_progress = swap
        self._head_source = {
            0: {"ace_index": 0, "slot": 1},
            1: None,
            2: None,
            3: None,
        }
        self._loading_heads = set()
        self._sensor_present = sensor_present
        self._sensor = object() if sensor_exists else None
        self.saved = 0
        self.messages = []
        self.printer = SimpleNamespace(
            lookup_object=self.lookup_object
        )

    def lookup_object(self, name, default=None):
        if name == "ace_bg_swap":
            return None
        if name == "filament_motion_sensor e0_filament":
            return self._sensor
        return default

    def head_uses_ace(self, head):
        return True

    def _feed_op_running(self, head):
        return False

    def _head_filament_present(self, sensor, head):
        return self._sensor_present

    def _save_head_source(self):
        self.saved += 1

    def _t(self, *args, **kwargs):
        return "source cleared"

    def _disp(self, value):
        return value

    def log_always(self, message):
        self.messages.append(message)


@pytest.mark.parametrize("connected,reconnecting,swap", [
    (False, False, False),
    (True, True, False),
    (True, False, True),
])
def test_head_source_survives_connection_and_swap_transitions(
        connected, reconnecting, swap):
    fake = RecoveryFixture(
        connected=connected,
        reconnecting=reconnecting,
        swap=swap,
    )
    engine()._clear_sources_on_slot_empty(fake, 0, 1)
    assert fake._head_source[0] == {
        "ace_index": 0, "slot": 1
    }
    assert fake.saved == 0


@pytest.mark.parametrize("sensor_present,sensor_exists", [
    (True, True),
    (False, False),
])
def test_head_source_preserved_without_confirmed_empty_sensor(
        sensor_present, sensor_exists):
    fake = RecoveryFixture(
        sensor_present=sensor_present,
        sensor_exists=sensor_exists,
    )
    engine()._clear_sources_on_slot_empty(fake, 0, 1)
    assert fake._head_source[0] is not None
    assert fake.saved == 0


def test_confirmed_empty_head_clears_stale_source():
    fake = RecoveryFixture(sensor_present=False)
    engine()._clear_sources_on_slot_empty(fake, 0, 1)
    assert fake._head_source[0] is None
    assert fake.saved == 1


@pytest.mark.parametrize("sensor_value,expected", [
    (True, True),
    (None, True),
    (False, False),
])
def test_slot_booking_protects_unknown_toolhead_sensor(
        sensor_value, expected):
    sensor = SimpleNamespace(
        get_status=lambda eventtime: {
            "filament_detected": sensor_value
        }
    )
    fake = SimpleNamespace(
        _get_heads_for_ace_slot=lambda ace, slot: [0],
        printer=SimpleNamespace(
            lookup_object=lambda name, default=None: sensor
        ),
    )
    result = engine()._slot_still_feeds_filament(fake, 0, 1)
    assert result is expected


def test_disconnect_preserves_host_tag_reads():
    fake = SimpleNamespace(
        _gen1_tunnel_tried={0: {1}},
        _gen1_seen_empty={0: {1}},
        _v2_filament_info_per_ace={
            0: {
                0: {"uid": "DEVICE", "host": False},
                1: {"uid": "HOST", "host": True},
            }
        },
    )
    engine()._drop_device_tag_reads(fake, 0)
    assert fake._v2_filament_info_per_ace[0] == {
        1: {"uid": "HOST", "host": True}
    }
    assert 0 not in fake._gen1_tunnel_tried
    assert 0 not in fake._gen1_seen_empty
