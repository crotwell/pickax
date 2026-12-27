"""Exercise USGS flag visibility through the picker without a network or GUI."""
import numpy as np
import pytest
from matplotlib.backend_bases import KeyEvent, MouseEvent
from obspy import Stream, Trace, UTCDateTime
from obspy.core.event import CreationInfo, Event, Pick, WaveformStreamID

from pickax import PickAx, PickAxConfig


@pytest.fixture
def picker():
    trace = Trace(np.arange(101, dtype=float), header=dict(
        network="XX", station="TEST", channel="BHZ", sampling_rate=10.0))
    waveform = WaveformStreamID(seed_string=trace.id)
    event = Event(picks=[
        Pick(time=UTCDateTime(2), waveform_id=waveform, phase_hint="P",
             creation_info=CreationInfo(agency_id="us")),
        Pick(time=UTCDateTime(4), waveform_id=waveform, phase_hint="S",
             resource_id="quakeml:us.anss.org/pick/example/123"),
        Pick(time=UTCDateTime(5), waveform_id=waveform, phase_hint="P",
             creation_info=CreationInfo(agency_id="NZ")),
        Pick(time=UTCDateTime(6), waveform_id=waveform, phase_hint="S",
             creation_info=CreationInfo(author="analyst")),
    ])
    config = PickAxConfig()
    config.creation_info = CreationInfo(author="analyst")
    app = PickAx(Stream([trace]), event, config=config)
    yield app
    app.close()


def toggle(app):
    canvas = app.fig.canvas
    canvas.callbacks.process("key_press_event", KeyEvent("key_press_event", canvas, key="u"))


def visibility(app):
    flags = app.seismographList[0].flags
    lines = [flag.line_artist.get_visible() for flag in flags]
    assert lines == [flag.label_artist.get_visible() for flag in flags]
    return lines


def test_toggle_only_usgs_picks(picker):
    before = picker.qmlevent.copy()
    ax = picker.seismographList[0].ax
    ax.set_xlim(1, 8)
    assert visibility(picker) == [True] * 4
    toggle(picker)
    assert visibility(picker) == [False, False, True, True]
    assert ax.get_xlim() == (1, 8)
    assert picker.qmlevent == before
    toggle(picker)
    assert visibility(picker) == [True] * 4
    assert picker.qmlevent == before


def test_hidden_flags_stay_hidden_after_redraw_and_navigation(picker):
    toggle(picker)
    picker.seismographList[0].draw()
    assert visibility(picker) == [False, False, True, True]
    picker.update_data(picker.stream, picker.qmlevent.copy())
    assert visibility(picker) == [False, False, True, True]


def test_start_hidden_and_pick_manually(picker):
    picker.config.show_usgs_picks = False
    picker.draw()
    assert visibility(picker) == [False, False, True, True]
    sg = picker.seismographList[0]
    x, y = sg.ax.transData.transform((2, 50))
    mouse = MouseEvent("button_press_event", picker.fig.canvas, x, y)
    assert not sg.flags[0].event_on_flag(mouse)
    picker.do_pick(mouse, phase="P")
    assert visibility(picker) == [False, False, True, True, True]
    toggle(picker)
    assert visibility(picker) == [True] * 5
