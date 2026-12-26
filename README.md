<img src="docs/images/logo.svg" width="96" align="right" alt="">

# Remappy Buttons

Back buttons, vibration and touchpad for gaming handhelds with SteamOS, in plain English. A [Decky Loader](https://decky.xyz/) plugin that knows which handheld it is on and shows only what that one can do.

Made for the Lenovo Legion Go. Its two partners are [Steamy Power](https://github.com/BryanPuckettGH/steamy-power) for the fan and the power, and [Glowy Lights](https://github.com/BryanPuckettGH/glowy-lights) for the lights and startup movies. Each app can install and open the others.

![The panel on a Legion Go: every back button with its job, picking a job, and buttons that belong to one game](docs/images/panel.webp)

*All pictures here come from the app on simulated handhelds, not from real ones.*

<a href="https://www.buymeacoffee.com/builtbyaveteran"><img src="docs/images/coffee-button.png" width="217" height="50" alt="Buy me a coffee"></a>

## Does it work on mine?

![The app draws your own handheld with its back buttons: Legion Go, Legion Go 2, Legion Go S, ROG Ally family, MSI Claw and Steam Deck](docs/images/handhelds.webp)

| Handheld | Back buttons | Vibration | Touchpad | Tried on a real one |
|---|---|---|---|---|
| **Legion Go** | Y1, Y2, Y3, M2, M3 | Strength and feel | On or off, and its vibration | The back buttons. Vibration not yet sure |
| **Legion Go 2** | Y1, Y2, Y3, M1, M2, M3 | Strength and feel | On or off, and its vibration | Not yet |
| **Legion Go S** | Y1, Y2 | | On or off | Not yet |
| **ROG Ally, Ally X, Xbox Ally, Xbox Ally X** | Both | Strength | | Not yet |
| **MSI Claw** (all models) | Both | Strength | | Not yet |
| **OneXPlayer** | On some | Strength | | Not yet |
| **Zotac Zone, GPD, AYANEO** | On some | | | Not yet |
| **Steam Deck** LCD and OLED | Steam does this itself | | | |
| Anything else | Left alone. You can send a report | | | |

"Not yet" means: built from the source code of SteamOS and from what other makers measured, and tested on a simulated one. The app says so too. **You can change that:** do the test in the app, press **Tell us**, or open [a report](https://github.com/BryanPuckettGH/remappy-buttons/issues/new?template=handheld-report.yml). What each model can and cannot do, and why, is in [docs/HANDHELDS.md](docs/HANDHELDS.md).

It is made for SteamOS. **Bazzite** should work too: on simulated handhelds it did, on a real one nobody has tried it.

## Install

You need Decky Loader. Turn off other apps for the back buttons in Decky first, for example LegionGoRemapper, or they will fight over the buttons. There is no need to unzip anything.

**From Steamy Power or Glowy Lights:** open it and press **Get it** next to Remappy Buttons.

**From the zip**

1. On the handheld, download [RemappyButtons.zip](https://github.com/BryanPuckettGH/remappy-buttons/releases/latest/download/RemappyButtons.zip). Do not unzip it.
2. In Game Mode open Decky, go to its settings, General, and turn on Developer mode.
3. In the new Developer tab choose **Install Plugin from ZIP File** and pick the file.

**With one command** (Desktop Mode, Konsole)

```bash
curl -fL https://raw.githubusercontent.com/BryanPuckettGH/remappy-buttons/main/install.sh | bash
```

**Updates** show up by themselves when you open the app: update, later, or skip this version. The window shows your version, the new one and what changed. Your settings are kept.

**The first time you open it,** a window says which handheld it found, and where to find what. Is it the wrong one, or none? Pick yours from the list, also later under **Advanced**. The app still uses only what it really finds on the device, so a wrong pick breaks nothing, and **Let the app find out** takes you back. If one of our other apps already asked, this one does not ask again.

**A test of your buttons** comes next, if you like. The app asks for one back button after the other and learns what each one is on your handheld. Pressed the wrong one? Go back and do it again. Then all of them get another job for a moment, to see that it arrives, and you feel each strength of the vibration. If a job does not arrive, the app tries a second way where one is known. At the end you see everything in a list and press **Save**. If something did not work, it offers you a report.

**Is the Decky button gone?** Steam changed in December 2026. Update Steam and Decky; Decky has to be 4.0.0 or newer.

## You used Glowy for your buttons?

Until December 2026 the back buttons, the vibration and the touchpad were a part of Glowy. Install this app and everything you chose there comes along by itself: every job, every game with its own buttons, the vibration and the touchpad. If your Glowy is older than 1.10.0, this app asks you to update it first, with one press. Until then it changes nothing, so the two never pull at the same button.

Glowy keeps your lights and startup movies. Settings you saved to a file in Glowy show up under **Save or restore settings** here too, if there are buttons in them.

## What it does

**Back buttons** can take over another button, a direction of a stick, Steam's menu, the quick menu or a screenshot. Or do nothing at all, when you keep pressing them by accident. On the original Legion Go that is Y1, Y2, Y3, M2 and M3. M1 clicks on its own there, but the controllers send the same signal for it as for RB, so it does what RB does. A button that the test does not find on your handheld is left out. The jobs go through SteamOS itself, so nothing is stored in the controllers.

**The picture at the top** shows what every button does right now. A button lights up there when you press it, on the Legion Go also the ones on the front and the wheel.

**One game can be different.** While a game runs, choose whether a job counts for every game or only for this one. **Advanced** lists the games that have their own, and one press takes a game back to the jobs for all games.

**Vibration and touchpad:** how strong, how it feels, and turning the touchpad off, where the handheld offers it.

**Battery of each controller** on the Legion Go and Legion Go 2: under the picture at the top. Steam itself does not show it, and a controller that runs empty just stops. Under **Advanced** you choose after how many minutes a detached one turns itself off.

**Buttons do nothing?** After sleep SteamOS can lose the controllers, and then no button works. **Advanced**, **Help** can connect them again, by touch. On the Legion Go and Legion Go 2 the app also does it by itself when SteamOS has clearly lost them, and tells you. That can be turned off in the same window. It starts one part of SteamOS again, [InputPlumber](https://github.com/ShadowBlip/InputPlumber/issues/736).

**A, B, the triggers and the sticks** are not in here. Steam does that well: press the STEAM button in a game and open its controller settings. Steam can give the back buttons a job too. Use one or the other, not both.

No setting changes until you pick something, and **Put everything back** undoes all of it.

## Languages

English, Español, Deutsch, Français, Português (Brasil) and 简体中文. The app follows the language of Steam, and the page on the phone follows the phone. Everything but English was translated by a computer, so some words may sound odd. Corrections are very welcome: [how to](CONTRIBUTING.md#words-and-languages).

## Privacy and safety

- **Everything goes back.** Turning the plugin off gives the buttons back. Uninstalling also puts the vibration and touchpad settings back.
- **The phone page** for a report exists only while its window is open, for ten minutes at most, on your own network, at an address with a random key.
- **One thing is sent, once per installation:** the model of your handheld, for example "Legion Go". That shows which handhelds to work on first. The app fetches a tiny file from GitHub that is named after the model, and GitHub counts how often. Updates are not counted. No name, no account and no serial number is sent. The code is in [counter.py](py_modules/remappy/counter.py).
- **Reports** hold no names, games, serial numbers or addresses. You see the text before you send it, and nothing is sent by itself.
- **Kid Mode** in Steamy Power locks this app too, with the same PIN.

It runs as root, because Linux lets nobody else change buttons and vibration. On an original Legion Go without InputPlumber it talks to the controllers through commands that are not official. Use it at your own risk.

## Something does not work?

Do the test first: **Advanced**, then **Test your buttons**. It finds out what works on yours, and the report then says so.

For a report open **Advanced**, then **Help and feedback**. Scan the code with a phone, copy the report, and paste it into [the form](https://github.com/BryanPuckettGH/remappy-buttons/issues/new?template=handheld-report.yml). Without a phone, the same report is a file on the desktop.

## Say thanks

The app is free. If it helped you, you can buy me a coffee: press the button, or scan the code with a phone.

<a href="https://www.buymeacoffee.com/builtbyaveteran"><img src="docs/images/coffee-button.png" width="217" height="50" alt="Buy me a coffee"></a>

<a href="https://www.buymeacoffee.com/builtbyaveteran"><img src="docs/images/coffee-qr.png" width="200" alt="QR code for buymeacoffee.com/builtbyaveteran"></a>

## More

- [docs/HANDHELDS.md](docs/HANDHELDS.md): every model in detail, and what is not proven yet
- [CONTRIBUTING.md](CONTRIBUTING.md): how to build and test it, and where to find what
- [changes.json](changes.json): what changed in each version

## Credits

The commands for the back buttons of the original Legion Go come from [LegionGoRemapper](https://github.com/aarron-lee/LegionGoRemapper) by Aarron Lee, BSD-3-Clause. Parts of the panel come from [Legion of Fans](https://github.com/marcodifatta/legion-of-fans) by marcodifatta, BSD-3-Clause, by way of Steamy Power. The QR code is drawn with [qrcode-generator](https://github.com/kazuhikoarase/qrcode-generator) by Kazuhiko Arase, MIT. Their notices are in [LICENSE](LICENSE).

What the other handhelds understand was learned from [InputPlumber](https://github.com/ShadowBlip/InputPlumber), [Armoury Tweaks](https://github.com/decky-slopware/decky-armoury-tweaks), [Ally Companion](https://github.com/bassobr/Decky-Ally-Companion), [decky-controller-battery](https://github.com/tobipjuk/decky-controller-battery), [Legion Go 2 Companion](https://github.com/Rayekkk/LegionGo2Companion), [Handheld Daemon](https://github.com/hhd-dev/hhd) and the Linux drivers. No code was copied from them. Thank you for measuring and sharing.

None of these projects endorse this one. Not made by Lenovo, ASUS, MSI or Valve.
