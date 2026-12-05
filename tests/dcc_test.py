#!/usr/bin/env python3
# SPDX-License-Identifier: CC0-1.0
# Public-domain example code (CC0) - see ../LICENSE.
"""B-LS Wire Test: DeviceCommunicationControl, with a password (DM-DCC-B).

    python3 tests/dcc_test.py [--exe build/BACnetExampleBLS] [--port 47840]

Cl. 16.1.1.3.1: "If the 'Password' parameter is invalid or absent when a password is
required ... an Error-PDU with 'Error Class' = SECURITY and 'Error Code' =
PASSWORD_FAILURE shall be issued." Cl. 16.1.2: with DISABLE_INITIATION "the responding
BACnet-user shall discontinue the initiation of messages except for I-Am requests
issued in accordance with the Who-Is service procedure" - it stops initiating, and
keeps answering. The plain DISABLE (stop answering too) is deprecated, and a device at
Protocol_Revision 30 refuses it.

What it checks is what a management station sees:

    1. When it fails: DISABLE_INITIATION with a wrong password, and with none ->
       SECURITY / PASSWORD_FAILURE each time; the deprecated DISABLE with the right
       password -> SERVICES / SERVICE_REQUEST_DENIED. The supervisor still answers.
    2. DISABLE_INITIATION with the right password -> SimpleACK, and the console says
       so; a ReadProperty and a Who-Is are still answered ("disable initiation", not
       "disable").
    3. ENABLE with the right password -> SimpleACK; the supervisor answers as before.
    4. Started without --dcc-password, the supervisor requires none: a request with no
       password is accepted.

Exit code 0 = every check passed.
"""
import sys

import lighting_setup as setup  # first: it puts the vendored wiretest/ on sys.path
import wiretest
from wiretest import PROPERTY_PRESENT_VALUE, alarm, record

PASSWORD = "olive"   # started with --dcc-password olive
SECURITY_PASSWORD_FAILURE = (alarm.ERROR_CLASS_SECURITY, alarm.ERROR_CODE_PASSWORD_FAILURE)
SERVICES_SERVICE_REQUEST_DENIED = (alarm.ERROR_CLASS_SERVICES, alarm.ERROR_CODE_SERVICE_REQUEST_DENIED)


def dcc(light, enable_disable, password=None):
    return light.client.device_communication_control(light.port, enable_disable, password)


def answers(light):
    """True if the supervisor still answers a ReadProperty (Lighting Output 1 Present_Value)."""
    return isinstance(light.value(PROPERTY_PRESENT_VALUE), float)


def with_password(args, light):
    example = setup.start_light(args, options=["--dcc-password", PASSWORD])
    try:
        record("Started with --dcc-password: the console says a password is required (and not what it is)",
               "requires a password (--dcc-password)" in example.output() and PASSWORD not in example.output())

        # 1. When it fails.
        answer = dcc(light, alarm.DCC_DISABLE_INITIATION, "wrong")
        record("When it fails: DISABLE_INITIATION, wrong password -> SECURITY / PASSWORD_FAILURE",
               answer.error == SECURITY_PASSWORD_FAILURE, answer.describe())
        answer = dcc(light, alarm.DCC_DISABLE_INITIATION)
        record("When it fails: DISABLE_INITIATION, no password -> SECURITY / PASSWORD_FAILURE",
               answer.error == SECURITY_PASSWORD_FAILURE, answer.describe())
        answer = dcc(light, alarm.DCC_DISABLE, PASSWORD)
        record("When it fails: DISABLE (deprecated), right password -> SERVICES / SERVICE_REQUEST_DENIED",
               answer.error == SERVICES_SERVICE_REQUEST_DENIED, answer.describe())
        record("... and after the refusals the supervisor still answers a ReadProperty", answers(light))

        # 2. Disable initiation: still answering.
        answer = dcc(light, alarm.DCC_DISABLE_INITIATION, PASSWORD)
        record("DISABLE_INITIATION with the right password -> SimpleACK", answer.acked, answer.describe())
        record("... the console shows the request", "DeviceCommunicationControl: disable-initiation" in example.output())
        record("... a ReadProperty is still answered", answers(light))
        record("... a Who-Is is still answered with an I-Am (cl. 16.1.2 exempts it)",
               light.client.who_is(light.port, setup.DEVICE_INSTANCE, attempts=3, timeout=1.0) is not None)

        # 3. Enable.
        answer = dcc(light, alarm.DCC_ENABLE, PASSWORD)
        record("ENABLE with the right password -> SimpleACK", answer.acked, answer.describe())
        record("... the console shows the request", "DeviceCommunicationControl: enable" in example.output())
        record("... and the supervisor answers a ReadProperty", answers(light))
    finally:
        example.stop()
        if not all(wiretest.results.RESULTS):
            example.keep_log()


def without_password(args, light):
    example = setup.start_light(args)
    try:
        answer = dcc(light, alarm.DCC_ENABLE)
        record("Started without --dcc-password: ENABLE with no password -> SimpleACK (none required)",
               answer.acked, answer.describe())
    finally:
        example.stop()
        if not all(wiretest.results.RESULTS):
            example.keep_log()


def main():
    args = setup.parser(__doc__).parse_args()
    light = setup.Light(args)
    try:
        with_password(args, light)
        without_password(args, light)
    finally:
        light.close()
    return wiretest.summary()


if __name__ == "__main__":
    sys.exit(main())
