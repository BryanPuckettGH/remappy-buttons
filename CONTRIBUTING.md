# Building and testing

```bash
pnpm install
pnpm test          # needs python3 and pytest
pnpm run typecheck
pnpm run package   # download/RemappyButtons.zip
```

No handheld is needed. The tests run the whole app on simulated ones: `tests/fakes.py` is a Legion Go, and `tests/handheld_sim.py` holds 23 more, which refuse things the way the real drivers do.

## A new version

1. Raise the version in `package.json`.
2. Say in `changes.json` what changed, in plain words. The app shows this text in its update window.
3. Run `pnpm run package` and commit the zip with the rest.

Once it is on `main`, every installed copy offers it as an update. GitHub runs the tests on every push, and one of them fails if the zip was not rebuilt. When they pass, GitHub also puts the zip out as a release. The install command and the download link take that one, because GitHub counts its downloads; the app itself only counts its model once (`counter.py`), with files in a release of its own, `handheld-count`. Never delete that release or replace its files: the count would start from 0 again.

## Rules

- Nothing changes until somebody picks something, and everything can be put back.
- The device decides, not its name: a control is shown only if its file is there, and a back button only if InputPlumber knows it.
- Never send a command to a handheld it was not seen working on. Say "not tried yet" instead.
- Two apps never change the same button. How the buttons come over from Glowy is told in `py_modules/remappy/takeover.py`.
- Plain words. If a child would not understand it, it is not ready.

## Words and languages

Every word on the handheld is in `src/strings/`, one file for each language, and the few on the phone are in `py_modules/remappy/phrases.py`. All but English were translated by a computer. If something sounds odd in your language, change it there and open a pull request, or tell us in [an issue](https://github.com/BryanPuckettGH/remappy-buttons/issues).

- Short and plain, as you would say it to a child. Everybody is spoken to as a friend.
- Names stay: Remappy Buttons, Glowy Lights, Steamy Power, SteamOS, Decky, Kid Mode's PIN, the letters on the buttons.
- A new language needs a file like `es.ts`, a line in `src/strings/index.ts`, and its words in `phrases.py`.
- `pnpm run typecheck` tells whether anything is missing.

## Where to find what

| File | Holds |
|---|---|
| `main.py` | What the panel can ask for |
| **The handheld** | |
| `py_modules/remappy/devices.py` | Which handheld is this? |
| `py_modules/remappy/gear.py` | What this app can do on each one |
| `py_modules/remappy/hw.py`, `report.py` | Finding the hardware, and the report about it |
| `src/pickwindow.tsx`, `handheld.tsx`, `welcomewindow.tsx` | Picking it by hand, and the first window |
| `py_modules/remappy/check.py`, `src/check.tsx` | The test: which back button is which, do their jobs arrive, vibration |
| **The buttons** | |
| `py_modules/remappy/plumber.py`, `src/buttons.tsx`, `src/jobs.tsx` | Jobs for the back buttons, through InputPlumber |
| `py_modules/remappy/pad.py` | The original Legion Go without InputPlumber: jobs in the controllers, and which button is pressed |
| `py_modules/remappy/gamepad.py` | Which button is pressed, as a game sees it |
| `py_modules/remappy/takeover.py`, `src/handover.tsx` | The buttons come over from Glowy |
| `py_modules/remappy/reconnect.py`, `src/reconnect.tsx` | Controllers that SteamOS has lost |
| **The rest** | |
| `py_modules/remappy/controls.py` | Vibration and touchpad settings |
| `py_modules/remappy/counter.py` | Counts the model of the handheld, once per installation |
| `py_modules/remappy/cells.py` | The battery of each controller |
| `py_modules/remappy/phone.py`, `pages.py`, `phrases.py` | The report on a phone, with its words |
| **The panel** | |
| `src/index.tsx` | The panel from top to bottom |
| `src/hero.tsx`, `shapes.tsx` | The drawing at the top, one for each kind of handheld |
| `src/games.tsx` | The games with their own buttons |
| `src/strings/` | Every visible word, one file for each language |

These files are the same in all three of our apps: `update.py`, `backups.py`, `kidmode.py`, `devices.py`, `goodbye.py`, `counter.py`, `updatewindow.tsx`, `pickwindow.tsx`, `welcomewindow.tsx` and `coffee.tsx`. A change there belongs into [Steamy Power](https://github.com/BryanPuckettGH/steamy-power) first.
