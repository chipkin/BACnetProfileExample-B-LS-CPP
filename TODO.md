# TODO

Open items and known limits at 1.3.1. Nothing here stops the example from
building, running or answering a client as [README.md](README.md) describes. Where
a line has a `ref:` tag, quote it when you contact Chipkin support.

## Known gaps

- **Calendar 1 ("Cream") has an empty `Date_List`.** It is added with plain
  `BACnetStack_AddObject`, so `Date_List` is empty and `Present_Value` is always
  `false`. The stack offers a stack-held Calendar (`BACnetStack_AddCalendarObject`,
  which keeps a Date_List, and a Schedule exception that references it); this
  example does not use it yet. Schedule 1's exception event uses the direct date
  form, so it does not depend on the Calendar.
- **Channel 1 does not serve `Reliability`.** It is optional on a Channel (Table
  12-62). cl. 12.53.9 says that after a FAILED fan-out it should say why
  (COMMUNICATION_FAILURE for an offline member); `Write_Status` (required) carries
  the failure today. The stack serves Reliability with the cause if the application
  enables the property (`BACnetStack_AddChannelObject`'s doc); this example does not.
- **A Null written through the Channel** (relinquish) that a member answers with
  INVALID_DATATYPE "shall not be treated as a FAILED value" (cl. 12.53.7). The stack
  keeps `Write_Status` and documents this rule; no member here answers a Null that
  way, so it is not checked here.
- **`Last_Priority` reads 12 from start-up, not 16.** Schedule 1 writes Channel 1
  at Priority_For_Writing 12 on the first tick, so a conformance test that expects
  the initial 16 (cl. 12.53.6) sees 12.
- **`'s'` does nothing**: `main()` has no `case` for `KeyCommand::DemoAdvance`.
- **The device hears its own broadcasts.** The operating system delivers a datagram
  sent to the subnet broadcast address back to the sending socket, so the start-up
  I-Am is received by the device itself. The stack logs this as `Error:` lines at
  start-up (see the README); it is harmless. (ref: stack #4604)
- **Spec text to check:** the 135-2024 cl. 21 ASN.1 reads
  `BACnetGroupChannelValue ::= SEQUENCE { channel [0] Unsigned16, value [1]
  BACnetChannelValue, overriding-priority [2] ... OPTIONAL }`, while cl. 15.11.1.1.3's
  prose names "(channel number, overridingPriority, value)" tuples and the stack (and
  `wiretest/codec.py` `write_group_request`) encode channel [0], overriding-priority
  [1], then the untagged value. Needs a look at the printed standard.

## Not implemented, on purpose

- **No ReadPropertyMultiple, no COV, no alarming, no trending, no backup/restore.**
  A B-LS does not require them (ANSI/ASHRAE 135-2024 Annex L.11), and the device
  rejects those requests.
- **The DeviceCommunicationControl password is a command-line option**
  (`--dcc-password`, default none: any request is accepted). It shows in process
  listings and shell history; a shipped device would keep it in protected storage.
- **The Device's `Object_Name` and instance are set at start-up** (`--deviceName`,
  `--deviceID`), not over the network, and are not kept across a restart. The same
  holds for the lighting state, Channel 1 and the time a TimeSynchronization set.
- **The lamp is simulated.** A blink-warn prints a line; drive your dimming
  hardware from the engine's `Tracking_Value` instead (`main.cpp` section 3).

## Not covered by the Wire Tests

- Schedule and Calendar scenarios that need a test harness to configure the
  Schedule (SCHED-E-B) are not run; the Wire Tests check Schedule 1's start-up write.
- DeviceCommunicationControl DISABLE_INITIATION is checked only for Channel 1's
  remote member (`tests/channel_fanout_test.py` section 7).
