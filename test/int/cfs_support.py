"""cfs_support.py:

Helpers shared by the integration tests that look at the cFS system from outside the F Prime
application.
"""

PROBE = "FPrimeApp.osalProbe"


def osal_objects(api, timeout=10):
    """OSAL objects in use in the cFS process, by object type, as OsalProbe reports them"""
    api.clear_histories()
    api.send_and_assert_command(f"{PROBE}.REPORT_OSAL_OBJECTS", max_delay=timeout)
    event = api.await_event(f"{PROBE}.OsalObjects", start=0, timeout=timeout)
    assert event, "No OsalObjects event"
    return dict(event.get_args()[0].val)
