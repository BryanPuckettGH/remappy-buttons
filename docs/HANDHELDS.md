# Handhelds

The app looks up which handheld it is on, and shows only what that one can do. On one it does not know, everything is left alone.

**Nothing in this app was tried on a real handheld yet.** It comes from the source code of SteamOS and its Linux drivers, and from makers of other apps who measured their own handheld (see the credits in the [README](../README.md#credits)). It was then tested on simulated devices that refuse the same things as the real drivers do. Reports from owners are what moves a line from "expected" to "works".

## Which one is it?

The name that the maker wrote into the device says it. If that name is missing or was changed, you can pick yours by hand, in the welcome window or under **Advanced**. **Automatic** goes back.

A wrong pick does no harm. The app opens only what it also finds: the controllers of that handheld, and the back buttons that SteamOS itself reports. An original Legion Go that was picked by hand is treated like a Legion Go 2: the direct commands stay with one that says itself what it is. The pick counts for Steamy Power and Glowy Lights too, and stays when the app is updated.

## The short check

It asks you, because "no error" is not proof that something works.

| | The usual way | The second way, tried only if you say no |
|---|---|---|
| Back buttons, original Legion Go | InputPlumber | Jobs stored in the controllers |
| Back buttons, all others | InputPlumber | None known |
| Vibration | InputPlumber | Steam's own test |

For the back buttons, each gets the job of pressing the left stick for a moment, and the app listens whether that arrives. What works is remembered for this handheld only, so it is not in a backup. Afterwards your own choices are back.

## What each one can do

| | Back buttons | Vibration | Touchpad | Pressed buttons light up | Controller batteries |
|---|---|---|---|---|---|
| Legion Go | Y1 Y2 Y3 M2 M3 | 3 strengths or off, 5 styles | On or off, vibration | Yes | Yes |
| Legion Go 2 | Y1 Y2 Y3 M1 M2 M3 | 3 strengths or off, 5 styles | On or off, vibration | Yes | Yes |
| Legion Go S | Y1 Y2 | | On or off | | |
| ROG Ally, Ally X, Xbox Ally, Xbox Ally X | L4 R4 | 4 strengths | | | |
| MSI Claw | L4 R4 | 4 strengths | | | |
| OneXPlayer | Some models | 4 strengths | | | |
| Zotac Zone, GPD, AYANEO, AYN Loki | Some models | | | | |
| Steam Deck | Steam does it | | | | |

Backups and the report are there on every handheld, also on those that are not in this list.

## Good to know

**Back buttons.** The app gives them their jobs through [InputPlumber](https://github.com/ShadowBlip/InputPlumber), the part of SteamOS that turns the controllers into the gamepad a game sees. It keeps a list of what each button does. The app adds one line per button, leaves all other lines as they are, and takes its own out again when you switch it off. Nothing is written to a file or into the controllers. Which buttons there are, InputPlumber says itself, so the app offers no others. Outside of the Legion family the app calls them L4, L5, R4 and R5, as Steam does.

**The original Legion Go without InputPlumber.** Only there, or if the short check showed that nothing else works, the jobs are stored in the controllers, as [LegionGoRemapper](https://github.com/aarron-lee/LegionGoRemapper) does it. Steam's menu, the quick menu, a screenshot and "Nothing" are not possible that way.

**Steam Deck.** Steam's own controller settings give the back buttons their jobs, for each game, and do that well. So this app leaves them alone and says where to find it.

**From Glowy.** The jobs move over in steps, so that the two apps never write at the same time: this app copies them, Glowy takes its own lines out and says that it is done, and only then this app begins. The steps are told in [takeover.py](../py_modules/remappy/takeover.py).

**Controllers that come off** (Legion Go and Legion Go 2). Each one has a battery of its own, and tells its level in the same messages that carry the buttons. The app only listens. The minutes until a detached one turns itself off are a setting of the Linux driver, which needs the controller software of 2025 or newer. If the driver says "never" before your first change, **Put everything back** leaves the minutes you chose: it says the same when a controller did not answer, and one that never turns off runs empty.

**ROG Ally family.** SteamOS before 3.9.8 refuses a vibration of more than 64 of 100; there the app tells the controllers directly. The controllers forget the strength while they sleep, so the app sends it again.

## What is not proven yet

- The back buttons, on every handheld. The lines the app writes were read by InputPlumber itself, but no real button was pressed yet. The short check can settle that on yours. Holding a stick in one direction is the least certain job, because the real stick can interfere
- The battery of each controller and their turning off, in this app. Other makers read both on real devices
- Connecting lost controllers again. On a Legion Go 2 it helped its owners; whether the original needs it is not sure
- The vibration strength of a ROG Ally after sleep
- The second ways of the short check, and shaking the handheld through InputPlumber
- Anything on Bazzite

## Help with yours

Open **Advanced**, do the short check, then open **Help and feedback** and send [a report](https://github.com/BryanPuckettGH/remappy-buttons/issues/new?template=handheld-report.yml). It says which button and vibration files your handheld has. That is what it takes to add one.
