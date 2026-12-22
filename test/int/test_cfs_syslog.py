"""test_cfs_syslog.py:

Runs the CfsSysLog integration tests of fprime_cfs in this deployment: a commanded assertion
(FPrimeApp.fatalTrigger.TRIGGER_ASSERT) becomes a FATAL whose ID must be in the ES system log
and that stops the F Prime application only. The assertion text is on the cFS console and in
the FATAL event, not in the system log.

Those tests leave the application deleted. The last test of this module starts it again
through cFE ES, for the tests conftest.py orders after this module.
"""

import importlib.util
from pathlib import Path

from cfs_support import start_application

LIBRARY_TESTS = (
    Path(__file__).resolve().parents[2]
    / "libs"
    / "fprime_cfs"
    / "FPrimeCfs"
    / "CfsSysLog"
    / "test"
    / "int"
    / "cfs_syslog_integration_test.py"
)

_spec = importlib.util.spec_from_file_location("cfs_syslog_integration_test", LIBRARY_TESTS)
_library = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_library)

# Fixtures of the library tests
cfs_console = _library.cfs_console
assertion_run = _library.assertion_run
# The library tests, in their order
test_fatal_id_in_system_log_dump = _library.test_fatal_id_in_system_log_dump
test_assert_text_on_console_and_in_fatal_event = _library.test_assert_text_on_console_and_in_fatal_event
test_assert_text_not_in_system_log = _library.test_assert_text_not_in_system_log
test_assert_stops_only_application = _library.test_assert_stops_only_application


def test_application_started_again(fprime_test_api, cfs_console_log, assertion_run):
    """START_APP brings the application back after the assertion, with its table recovered"""
    assert assertion_run["exited"], "The application was not deleted"
    loaded = start_application(fprime_test_api, cfs_console_log)
    assert loaded.get_args()[0].val == "RECOVERED", loaded.get_args()[0].val
