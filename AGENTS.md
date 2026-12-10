# AGENTS.md

Guidance for AI coding agents working in this repository. See
<https://agents.md/> for the format. Human contributors should read
[README.md](README.md) first, then [TUTORIAL.md](TUTORIAL.md).

## What this project is

A **tutorial** C++ example that implements the BACnet **B-LS (Lighting Supervisor)**
profile using the CAS BACnet Stack. It is one of a series - one git repo per
BACnet profile - and is the series' reference for the Channel object, a write to
a remote device, and an executing Schedule (see "Where the code came from"). The
top priority is that the code reads like a tutorial a customer can learn from and
copy-paste. Favour clarity over cleverness.

## Layout

This repository is self-contained:

- `main.cpp` - the example device.
- `common/` - the shared helper (vendored).
- `README.md` - what this example is. Keep it short and about THIS example only.
- `TUTORIAL.md` - how to extend and review the example. Long-form material that
  would bloat the README belongs here.
- `docs/PICS.md` - the Protocol Implementation Conformance Statement. Its
  objects-and-properties section is GENERATED from `docs/objects.json`; do not
  hand-edit between the `OBJECTS-PROPERTIES` markers.
- `TODO.md` - open items and known limits.
- `docs/objects.json` - the input to that generator. Update it in the same change
  as any `main.cpp` change that adds an object or a `GetProperty*` branch.
- `submodules/cas-bacnet-stack/` - the **CAS BACnet Stack** as a git submodule
  (private; compiled from source). After cloning, run
  `git submodule update --init --recursive`.

The `PROFILE-TABLE` block in README.md is also generated, from the example-series
repository's `docs/profile-table.md`. Edit it there, not here.

## Build

Plain CMake, identical on every platform, in the adapter's default SOURCE mode
(the stack's sources are compiled into the executable - no prebuilt library, no
DLL, no per-platform pre-step):

```bash
git submodule update --init --recursive   # once, if not cloned with --recursive
cmake -B build -S .
cmake --build build --config Release
```

The first build compiles the whole stack (~600 files) and takes a few minutes;
rebuilds after that are incremental and fast. Use `-D CAS_STACK_DIR=...` only if
your stack lives outside the bundled submodule. Do not reintroduce a link-mode
flag or a series-root build script into the documented build: a customer
downloads this repository on its own and must be able to build it with the two
commands above.

## Run

```bash
./build/BACnetExampleBLS [--port 47808] [--deviceID 389017] [--deviceName "Chipkin Example B-LS"] [--dcc-password <string>] [--xml]   # Linux/macOS
.\build\Release\BACnetExampleBLS.exe [--port 47808] [--deviceID 389017] [--deviceName "Chipkin Example B-LS"] [--dcc-password <string>] [--xml]   # Windows
```

Interactive keys: `h` help, `q` quit, up/down nudge Analog Input 1, `w` fire a
demo WriteGroup at Channel 1, `d` send a demo Who-Is to discover the remote
device. (`common/`'s `KeyCommand::DemoAdvance` / `'s'` is not wired to a `case`
in this `main.cpp`'s key-handling loop - pressing it is currently a no-op; the
Schedule's demo exception event fires on its own by wall clock regardless. See
[TUTORIAL.md](TUTORIAL.md#troubleshooting).)

## The stack version is not optional here

This example **requires** a stack with the Channel/Schedule engine, WriteGroup
and the Device_Address_Binding, present in the stack submodule this repository
builds with (`submodules/cas-bacnet-stack`, `6.x`). The stack writes a Channel's
remote members itself; there is no callback for the application to send that
WriteProperty, so do not add one. When the stack submodule moves, re-read
`BACnetStack_AddChannelObject`'s and `BACnetStack_AddObjectPropertyReferenceToChannel`'s
doc comments in `CASBACnetStackDLL.h` rather than assuming this file is still
accurate.

## Conventions

- Device is named "Chipkin Example B-LS"; objects use the series' colour names (Channel is
  "Garnet", Schedule "Saffron", Calendar "Cream", the seeded Lighting Output
  "Jade"); vendor id 389; device instance **389017**.
- Implement **only** what B-LS requires - DS-RP-B, DS-WP-A, DS-WP-B, DS-WG-E-B,
  DS-ALO-A, SCHED-E-B, DM-DDB-A/B, DM-DOB-B, DM-DCC-B, and DM-TS-B or DM-UTC-B
  (this example accepts both) - but expose **every required property** of each
  object for Protocol_Revision 30.
- Do **not** add COV, alarms, trending, or backup/restore - a B-LS does not
  require them.
- **Every service number is checked against
  `submodules/cas-bacnet-stack/source/BACnetServicesSupported.h`**, never
  remembered: readProperty=12, writeProperty=15, writeGroup=40,
  deviceCommunicationControl=17, timeSynchronization=32, utcTimeSynchronization=36.
- **Channel 1's Present_Value is read and written in two shapes.** The stack
  reads it like any commandable object (`Priority_Array` with an index 1..16,
  through `GetPropertyReal` / `GetPropertyBool`); a write arrives on
  `PROPERTY_IDENTIFIER_PRESENT_VALUE` with the `priority` argument. The
  Channel-specific branches in `SetPropertyReal` / `SetPropertyNull` also accept
  the `Priority_Array[index]` form. See `BACnetStack_AddChannelObject`'s doc comment.
- `Channel_Number` and `Control_Groups` must be served (`GetPropertyUnsignedInteger`)
  and writable, or an incoming WriteGroup never matches this Channel at all -
  see the `BACnetStack_AddChannelObject` doc's "IMPORTANT" note.
- Calendar 1's `Date_List` is empty (see [TODO.md](TODO.md)): it is added with
  plain `BACnetStack_AddObject`. Adopting `BACnetStack_AddCalendarObject` is the
  fix; do not invent a callback shape for it.
- `main.cpp` sections are numbered 1..11 in file order, named by what they do.
  Use BIBB names (DS-WG-E-B, DS-WP-A, SCHED-E-B, ...) in code comments, not
  internal feature tags.
- **Never edit `common/` in this repo alone** - it is a vendored copy shared by
  every example, with its own version and changelog. To change it: edit, bump the
  version, add a changelog entry, then re-copy into every example repository.

## How to verify a change

The Wire Tests in `tests/` automate the discovery half of this (README "Wire
Tests"): `python3 tests/run_wire_tests.py --exe build/BACnetExampleBLS`. Run them
after any change. The stack must be compiled with `STACK_OPTION_WRITE_GROUP`
(`CMakeLists.txt` does it for the default SOURCE build) or the example exits at
start-up. Beyond the Wire Tests, verification is behavioural:

1. Build, then run one instance on a clear UDP port. If any `AddObject`,
   `AddChannelObject`, `AddScheduleObject`, or `SetPropertyWritable` call
   failed, the process exits non-zero.
2. With a BACnet client, **Who-Is** → confirm **I-Am** from device 389017.
3. **ReadProperty** every required property of every object; confirm
   `Protocol_Revision` is 30 and `Object_List` lists all twelve objects.
4. Run the Wire Tests, `python3 tests/run_wire_tests.py --exe <the build>`, on
   Linux and Windows. `tests/channel_fanout_test.py` plays device 389016
   (`REMOTE_DEVICE_INSTANCE` in `main.cpp`) as a simulated device and sends the
   WriteGroups: it checks that one WriteGroup reaches Jade and device 389016, that
   Channel 1's `Write_Status` ends SUCCESSFUL, and what happens when a member
   fails (389016 offline, 389016 refusing, Jade refusing). Every check was shown
   to fail without the feature it checks (`tests/README.md`); keep it that way
   when you add one.
5. Confirm the Schedule writes Channel 1 at start-up (its demo exception covers
   today from 00:00:05) - this one is easy to observe without a second
   instance or an external client, and does not depend on the `'s'` key. The
   Channel passes it on to Jade (100 % at priority 12); device 389016 is not known
   yet, so `Write_Status` reads IN_PROGRESS for up to 40 s, then FAILED.
6. Confirm services that are not enabled (e.g. ReadPropertyMultiple, SubscribeCOV)
   are rejected.
7. If you changed the objects or their properties, regenerate `docs/PICS.md`
   (`python tools/gen-objects-properties.py BACnetProfileExample-B-LS-CPP` from
   the series root) and confirm no row comes out flagged with ⚠. Check it is
   current with `... --check` before committing.

## Where the code came from

Copy-source bookkeeping, kept here rather than in the customer-facing files
(`main.cpp`, README, TUTORIAL, PICS):

- `main.cpp` started from the series template B-SS-CPP, then B-SA-CPP (the
  commandable outputs) and B-LD-CPP (the Lighting Output).
- B-LD-CPP is the series' reference for the commandable **Lighting Output**:
  `main.cpp` sections 3 (the engine) and 7 (the Lighting_Command callbacks) here
  are copies of B-LD-CPP's sections 3 and 8, plus the Present_Value /
  Priority_Array wiring in `GetPropertyReal`, `GetPropertyBool`, `SetPropertyReal`
  and `SetPropertyNull`. B-LS has no lamp-failure simulation (B-LD's sections 4
  and 5); its one simulation line, `SimulationBlinkWarn()`, sits in section 3.
  When one changes, change the other.
- **DM-TS-B** (section 8) is the series' device clock, B-AAC-CPP's clock offset
  (as in B-LD-CPP): Local_Date / Local_Time read the host clock plus the offset
  the last TimeSynchronization set (this repository first kept a synced
  date-time). B-LS also enables DM-UTC-B, through the same callback.
- This repository is the series' reference for the **Channel object** (section 5,
  the Channel arms of the Get/Set callbacks, the Channel set-up in `main()`), a
  **write to a remote device** (the remote Channel reference; sections 5 and 10)
  and an **executing Schedule** (the Schedule set-up in `main()`). A later example
  that needs one of them copies it from here.
- DeviceCommunicationControl came from B-ASC-CPP. It checks the `--dcc-password`
  password with `CASExampleHelper::PasswordMatches`; `tests/dcc_test.py` covers it.
- `tests/discovery_test.py` is the series' discovery test from B-SS-CPP;
  `tests/fade_test.py`, `ramp_step_test.py`, `stop_priority_test.py`,
  `warn_test.py` and `refusal_test.py` are B-LD-CPP's Lighting Output tests.

## Releasing

Bump `APP_VERSION` in `main.cpp` and add an entry to [CHANGELOG.md](CHANGELOG.md),
then tag `vX.Y.Z`. The GitHub Actions workflow builds and publishes the release.

## License

See [LICENSE](LICENSE). The CAS BACnet Stack is a separate, commercially
licensed product and is not covered by it.
