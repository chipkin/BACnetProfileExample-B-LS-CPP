# TODO

Defects this example cannot fix itself, and what is still open in it. A defect that
the Wire Tests see is reported as a `[KNOWN GAP]` line by
[`tests/channel_fanout_test.py`](tests/README.md): reported on every run, not counted
as a failure. When one prints `[GAP CLOSED]` instead, the defect is fixed upstream -
turn its check into a counted one and delete the entry here.

Checked at stack `6.x` @ `1e7dffe2b` (6.0.23) for example v1.3.1, 2026-11-02. Re-verify
every entry whenever the Stack Pin moves.

## 1. The default preset did not compile WriteGroup (fixed upstream, workaround kept)

- **Where:** [chipkin/cas-bacnet-stack#3954](https://github.com/chipkin/cas-bacnet-stack/issues/3954) (closed).
- **What:** `CASBACnetStackOptions.h` says `STACK_OPTION_TARGET_FULL` "Enables ALL
  object types, ALL BIBBs/services", but `STACK_OPTION_WRITE_GROUP` was defined only by
  `STACK_OPTION_PROFILE_B_LS` and `BACNET_STACK_TESTTOOL`. Without it
  `BACnetStack_SetServiceEnabled(SERVICE_WRITE_GROUP)` fails (since stack #3031) and
  the example stops at start-up: `Error: Failed to enable the WriteGroup service.`
  At this pin the full preset defines it too.
- **Done here:** `CMakeLists.txt` still defines `STACK_OPTION_WRITE_GROUP` for the
  default SOURCE build (its comment predates the fix); a build without that line was
  not tried at this pin. A prebuilt library must be built with it; the Windows STATIC library
  used for the Wire Tests was built with `CL=-DSTACK_OPTION_WRITE_GROUP
  tools/build-stack-static.sh BACnetProfileExample-B-LS-CPP` (`-D`, not `/D`: Git Bash
  rewrites `/D...` into a path).

## 2. A Channel's Present_Value write reaches the application in two shapes (documented upstream)

- **Where:** [chipkin/cas-bacnet-stack#3955](https://github.com/chipkin/cas-bacnet-stack/issues/3955)
  (closed: the stack's header documentation was corrected to what the stack does).
- **What:** `BACnetStack_AddChannelObject`'s doc said the Set callbacks for a Channel's
  Present_Value are called with `propertyIdentifier = PriorityArray`, array index
  1..16. A client WriteProperty, an incoming WriteGroup and (now that Schedule 1
  references Present_Value) the Schedule all arrive as `Present_Value (85)` with the
  `priority` argument instead.
- **Done here:** `SetPropertyReal` and `SetPropertyNull` accept both shapes.

## 3. A member write the stack refuses to send reaches no hook (fixed upstream)

- **Where:** [chipkin/cas-bacnet-stack#4603](https://github.com/chipkin/cas-bacnet-stack/issues/4603).
- **What:** under DeviceCommunicationControl DISABLE_INITIATION the stack drops the
  Channel's WriteProperty to device 389016 (correctly, cl. 16.1) but called no hook
  for it. The stack now keeps Write_Status itself and fails that member at once, so
  the example's own tracking (and its DeviceCommunicationControl bookkeeping) is
  gone. `tests/channel_fanout_test.py` section 7 checks the result on the wire.

## Fixed upstream

- **A WriteProperty or a Schedule write to a Channel is propagated to its members**
  ([chipkin/cas-bacnet-stack#3956](https://github.com/chipkin/cas-bacnet-stack/issues/3956),
  fixed by the `6.x` @ `4238a39f` Stack Pin). 135-2024 cl. 12.53.5: "When
  Present_Value is written, the Channel object shall propagate that value to each of
  the members". Schedule 1's write and a client's WriteProperty now reach Jade and
  device 389016 like a WriteGroup; `Write_Status` follows every one of them, and the
  Wire Test's former `[KNOWN GAP]` lines are counted checks. Schedule 1's start-up
  write cannot reach device 389016: it is made on the first tick, before 389016's I-Am
  binds it, so the stack holds the member write for up to APDU_Timeout x
  (Number_Of_APDU_Retries + 1) = 40 s (`Write_Status` IN_PROGRESS, Channel writes
  refused BUSY) and then FAILS it, until the next write that reaches both members.
- **Error Code BUSY goes out with Error Class OBJECT**
  ([#3088](https://github.com/chipkin/cas-bacnet-stack/issues/3088) item CR2-F01-031,
  fixed by the same pin; cl. 12.53.5, cl. 18.2). A counted check now.

## Fixed here

- **The stack's Who-Is for device 389016 now reaches the subnet** (`common/` 3.4.0).
  The Device_Address_Binding sends its Who-Is with `broadcast = true` and an address
  copied from the last I-Am it heard - this device's own start-up I-Am, looped back -
  and `common/` up to 3.3.0 sent it unicast to this host
  (`TX 20 bytes to 192.168.3.64:47834 (broadcast) ... Who-Is`). 3.4.0 sends a
  broadcast addressed to its own socket to the subnet broadcast
  (`TX 20 bytes to 192.168.3.255:47821 (broadcast) ... Who-Is DNET=65535`). Now a
  counted check. The stack side - the meaning of `broadcast`, and the BBMD's two-hop
  re-broadcast - was
  [chipkin/cas-bacnet-stack#3933](https://github.com/chipkin/cas-bacnet-stack/issues/3933)
  and [#4014](https://github.com/chipkin/cas-bacnet-stack/issues/4014), both closed: the
  header documents `broadcast`, and at this pin a broadcast the stack addresses itself
  reaches the send callback with no address (`common/` 3.6.x sends it to the subnet).
- **Schedule 1 wrote Channel 1's `Priority_Array`**, a property a Channel does not have
  (Table 12-62). It references `Present_Value` now, written at Priority_For_Writing 12.
- **Write_Status was a constant `1`**, then kept by this example, and is now kept by
  the stack ([#4603](https://github.com/chipkin/cas-bacnet-stack/issues/4603) /
  #4694, `main.cpp` section 2e): IDLE until the first write to Channel 1, then
  IN_PROGRESS / SUCCESSFUL / FAILED (source/BACnetWriteStatus.h: idle 0, inProgress 1,
  successful 2, failed 3).
- **Last_Priority started at 0**; cl. 12.53.6 says 16.

## Open, not stack-owned

- **Reliability is not served.** It is optional on a Channel (Table 12-62). cl. 12.53.9
  says that after a FAILED fan-out it should say why (COMMUNICATION_FAILURE for the
  offline member). Write_Status (required) carries the failure today. At this pin the
  stack serves Reliability with the cause if the application enables the property
  (`BACnetStack_AddChannelObject` in `CASBACnetStackDLL.h`); this example does not.
- **A Null written through the Channel** (relinquish) that a member answers with
  INVALID_DATATYPE "shall not be treated as a FAILED value" (cl. 12.53.7). Write_Status
  is the stack's now; whether it follows this rule was not checked here, and no member
  here answers a Null that way.
- **Overlapping writes and a Schedule write during IN_PROGRESS are the stack's now.**
  The stack answers a WriteProperty BUSY while Write_Status is IN_PROGRESS; a
  WriteGroup, a Schedule or a Timer write has no one to answer, so it is applied and
  starts again from IN_PROGRESS (stack #4603).
- **`'s'` does nothing**: `main()` has no `case` for `KeyCommand::DemoAdvance`.
- **Calendar 1 ("Cream")** is added with plain `BACnetStack_AddObject`, so its
  `Date_List` is empty and `Present_Value` is `false`. Stack #2034 and #963 are closed:
  `BACnetStack_AddCalendarObject` now holds a Date_List and a Schedule exception can
  reference a stack-held Calendar. Not adopted yet.
- **Spec text to check (not a defect here):** the extracted 135-2024 cl. 21 ASN.1 reads
  `BACnetGroupChannelValue ::= SEQUENCE { channel [0] Unsigned16, value [1]
  BACnetChannelValue, overriding-priority [2] ... OPTIONAL }`, while cl. 15.11.1.1.3's
  prose names "(channel number, overridingPriority, value)" tuples and the stack (and
  `wiretest/codec.py` `write_group_request`) encode channel [0], overriding-priority [1], then the
  untagged value. Needs a look at the printed standard.

## Conformance rows that stay open (customers quoting support)

- **Channel 1's `Last_Priority` reads 12 where a BTL script expects 16.** Schedule 1
  writes Channel 1 at Priority_For_Writing 12, so `Last_Priority` reads 12 after a
  Schedule write; the BTL test 7.3.2.34.1 verifies 16 after its own WriteGroup. The
  test result is treated as a script limit, not an example defect.
- **Schedule and Calendar scenarios that need the test harness to configure the
  Schedule are not run** (SCHED-E-B).
- **IUT-initiated WriteProperty tests (DS-WP-A, DS-ALO-A) are not run**: they need
  a test harness that plays the remote device.
- **DM-DCC-B disable-initiation checks are skipped**; this device initiates the
  Channel's WriteProperty.
