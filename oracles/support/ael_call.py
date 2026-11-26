"""Shared by the generated L2 tests: call a candidate safely and pick Hypothesis settings.

Copied into the sandbox next to the generated tests; it never runs on the host.
"""

import copy
import itertools
import os
import signal
import types

from hypothesis import HealthCheck, Phase, settings

CALL_TIMEOUT_S = float(os.environ.get("AEL_CALL_TIMEOUT", "1.0"))
MAX_ITEMS = 100_000  # cap for generator outputs, so an endless generator still ends


class CallTimeout(BaseException):
    """BaseException so a candidate's own `except Exception` cannot swallow it."""


def call(fn, args):
    """("ok", value) | ("raise", exception name) | ("timeout", None), on a deep copy of args."""
    def on_alarm(signum, frame):
        raise CallTimeout

    previous = signal.signal(signal.SIGALRM, on_alarm)
    signal.setitimer(signal.ITIMER_REAL, CALL_TIMEOUT_S)
    try:
        out = fn(*copy.deepcopy(args))
        if isinstance(out, types.GeneratorType):
            out = list(itertools.islice(out, MAX_ITEMS))
        return "ok", out
    except CallTimeout:
        return "timeout", None
    except Exception as exc:  # the candidate failing is a result, not a harness error
        return "raise", type(exc).__name__
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def hypothesis_settings():
    """Example count and shrinking come from the job; the seed comes from --hypothesis-seed."""
    phases = [Phase.explicit, Phase.generate]
    if os.environ.get("AEL_SHRINK") == "1":
        phases.append(Phase.shrink)
    return settings(
        max_examples=int(os.environ.get("AEL_MAX_EXAMPLES", "200")),
        database=None, deadline=None, phases=phases, report_multiple_bugs=False,
        suppress_health_check=[HealthCheck.too_slow, HealthCheck.data_too_large],
    )
