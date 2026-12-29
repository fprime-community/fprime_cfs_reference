"""test_cfs_time.py:

Checks that the GDS shows the time cFS shows. FPrimeCfs.CfsSystemTime tags F Prime times with
TimeBase.TB_CFS_TIME, cFE spacecraft time counted from the cFE mission epoch
(CFE_MISSION_TIME_EPOCH_*, 1980-01-01 here). The GDS keeps the time base and the seconds cFE
counted; it has no epoch for the time base, so the test adds the cFE epoch itself. EvsMirror sends
each F Prime event to cFE EVS, which prints it on the cFS console with the cFE time, so the same
event carries both times.
"""

import datetime
import re

from cfs_support import await_console

# The event is on the cFS console within this time of the command
CONSOLE_TIMEOUT_S = 5.0
# EVS stamps the mirrored event just after F Prime stamped it; the console truncates to 10 us
EVENT_TOLERANCE_S = 1.0
# Telemetry packets go out at 1 Hz, with the time of the packet
TELEMETRY_TOLERANCE_S = 10.0
# cFE time starts near its epoch here (it is not set from a clock): the seconds the GDS stores are
# the run time of cFE, far below this, unless something moved them to another epoch
UPTIME_LIMIT_S = 10 * 365 * 86400
# cFE mission epoch: CFE_MISSION_TIME_EPOCH_* in fprime_cfs_reference_defs/example_mission_cfg.h
CFE_EPOCH = datetime.datetime(1980, 1, 1, tzinfo=datetime.timezone.utc)
# CFE_TIME_Print: year, day of year, time of day, 5 digits of fraction
CONSOLE_TIME = re.compile(r"EVS Port1 (\d{4}-\d{3}-\d{2}:\d{2}:\d{2})\.(\d{5}) ")
TEXT = "cfs-time-check"


def console_time(line):
    """UTC date and time EVS printed at the start of a console line"""
    match = CONSOLE_TIME.search(line)
    assert match is not None, f"No EVS time in: {line}"
    moment = datetime.datetime.strptime(match.group(1), "%Y-%j-%H:%M:%S")
    return moment.replace(microsecond=int(match.group(2)) * 10, tzinfo=datetime.timezone.utc)


def gds_time(data):
    """UTC date and time of an event or a channel: its TB_CFS_TIME seconds counted from the cFE epoch"""
    time = data.get_time()
    assert time.timeBase.val == "TB_CFS_TIME", f"GDS time base is {time.timeBase.val}"
    assert time.seconds < UPTIME_LIMIT_S, f"GDS seconds {time.seconds} are not counted from the cFE epoch"
    return CFE_EPOCH + datetime.timedelta(seconds=time.seconds, microseconds=time.useconds)


def test_gds_event_time_matches_cfs_console(fprime_test_api, cfs_console_log):
    """An event has the same date and time in the GDS as on the cFS console"""
    cmd_disp = fprime_test_api.get_mnemonic("Svc.CommandDispatcher")
    offset = cfs_console_log.stat().st_size
    results = fprime_test_api.send_and_assert_event(
        f"{cmd_disp}.CMD_NO_OP_STRING",
        [TEXT],
        events=[fprime_test_api.get_event_pred(f"{cmd_disp}.NoOpStringReceived")],
        timeout=10,
    )
    lines = await_console(cfs_console_log, offset, TEXT, CONSOLE_TIMEOUT_S)
    assert lines is not None, f"cFS console did not print the {TEXT} event"
    mirrored = [line for line in lines if TEXT in line and "EVS Port1" in line]
    assert mirrored, f"No EVS line for the {TEXT} event:\n" + "\n".join(lines)
    cfs = console_time(mirrored[0])
    gds = gds_time(results[0])
    difference = abs((cfs - gds).total_seconds())
    assert difference < EVENT_TOLERANCE_S, f"GDS event time {gds}, cFS console time {cfs}"


def test_gds_telemetry_time_matches_event_time(fprime_test_api):
    """A telemetry channel carries the cFS time the events carry"""
    cmd_disp = fprime_test_api.get_mnemonic("Svc.CommandDispatcher")
    event = fprime_test_api.send_and_assert_event(
        f"{cmd_disp}.CMD_NO_OP",
        events=[fprime_test_api.get_event_pred(f"{cmd_disp}.NoOpReceived")],
        timeout=10,
    )[0]
    channel = fprime_test_api.await_telemetry(f"{cmd_disp}.CommandsDispatched", start="NOW", timeout=10)
    assert channel is not None, "Did not receive CommandsDispatched telemetry"
    difference = abs((gds_time(channel) - gds_time(event)).total_seconds())
    assert difference < TELEMETRY_TOLERANCE_S, f"Telemetry {gds_time(channel)}, event {gds_time(event)}"
