import { callable } from "@decky/api";
import type { Maker } from "./pickwindow";
import type { Found } from "./updatewindow";

export type Scope = "all" | "game";
export type Side = "left" | "right";
export type Jobs = Record<string, string>;
export type Frame = {
  /** The back buttons that are pressed now. */
  held: string[];
  /** How far the sticks are moved, each from -4 to 4: left across and down, right across and down. */
  sticks: number[];
  /** The batteries in the controllers. A side that is asleep is missing. `loose`: not charging. */
  cells: Partial<Record<Side, { pct: number; loose: boolean }>>;
};
export type Kid = { on: boolean; locked: boolean; open_s: number; wait_s: number; forgot: boolean };
/** The controllers' own settings. Which ones there are depends on the handheld. */
export type Pad = Partial<Record<"rumble" | "rumble_style" | "touchpad" | "touchpad_rumble" | "strength" | "auto_off", string>>;
export type Device = {
  id: string | null; name: string | null; family: string | null; code: string | null; tested: boolean;
  /** Picked in the list. `found` is what the app recognized by itself, `fits`: were parts of it found here? */
  by_hand: boolean; found: string | null; fits: boolean;
};
/** What this handheld can do. The panel shows nothing else. */
export type Can = {
  remap: boolean;
  /** The back buttons that can get another job. */
  back: Partial<Record<Side, string[]>>;
  /** Also jobs that only InputPlumber can give: Steam's menus, a screenshot, nothing at all. */
  more_jobs: boolean;
  controls: (keyof Pad)[];
  detach: boolean;
  /** Buttons on the right that send the same as another one: {M1: "rb"}. */
  twins: Record<string, string>;
  /** The controllers say themselves which back button is pressed, also when it has a job. */
  hears: boolean;
  /** Steam gives the back buttons their jobs, so this app does not. */
  steam: boolean;
};
export const vibrates = (can: Can) => can.controls.includes("strength") || can.controls.includes("rumble");
export type OwnGame = { appid: string; name: string; buttons: Jobs };
export type Other = "steamy" | "glowy";
/** One of our other apps, with the name that Decky has for it here. */
export type Installed = { name: string; on: boolean } | null;
export type State = {
  version: string;
  supported: boolean;
  model: string | null;
  device: Device;
  can: Can;
  game: { appid: number | null; name: string | null };
  scope: Scope;
  buttons: Jobs;
  /** Does the running game have jobs of its own? */
  own: boolean;
  games: OwnGame[];
  pad: Pad;
  buttons_ok: boolean;
  rivals: { name: string; controls: string }[];
  /** Is InputPlumber in charge of the controllers? Then it can be started again. */
  reconnect: boolean;
  auto_reconnect: boolean;
  /** Whose are the buttons? "old": those of a Glowy that has to be updated first. See takeover.py. */
  handover: "mine" | "free" | "old" | "wait" | "done";
  /** How much came along from Glowy, until somebody has read it. */
  came: { buttons: number; games: number; pad: number } | null;
  sisters: Record<Other, Installed>;
  frame: Frame;
  kid: Kid;
  /** What the test found out here: does it work? */
  check: Partial<Record<"buttons" | "shake" | "levels", boolean>>;
  /** Did the owner go through all back buttons on this handheld? */
  tested: boolean;
  /** The known ways to give a back button a job, the usual one first. */
  ways: string[];
  /** Are there buttons that are not shown, because this handheld does not have them? */
  left_out: boolean;
  /** Nobody has read the welcome window on this handheld yet. */
  welcome: boolean;
  /** One of our other apps has asked already whether this is the right handheld. */
  asked: boolean;
};
export type Download = { error: string } | { error?: undefined; name: string; path: string; version: string; hash: string; again: boolean };
export type Place = { id: string; name: string; path: string };
/** `glowy`: saved in Glowy, while the buttons were a part of it. Those can only be read here. */
export type Backup = { place: string; name: string; saved_at: number; fits: boolean; glowy: boolean };

export const api = {
  getState: callable<[scope: Scope], State>("get_state"),
  getFrame: callable<[], Frame>("get_frame"),
  setButton: callable<[button: string, job: string | null, scope: Scope, appid: number | null], boolean>("set_button"),
  /** There is no such button on this handheld. */
  leaveOut: callable<[button: string], boolean>("leave_out"),
  bringBack: callable<[], boolean>("bring_back"),
  forgetGame: callable<[appid: string], boolean>("forget_game"),
  setReconnect: callable<[on: boolean], boolean>("set_reconnect"),
  connectControllers: callable<[], boolean>("connect_controllers"),
  readNews: callable<[], boolean>("read_news"),
  readPad: callable<[], Pad>("read_pad"),
  setPad: callable<[name: string, value: string], boolean>("set_pad"),
  setRunningGame: callable<[appid: number | null, name: string | null], boolean>("set_running_game"),
  putBack: callable<[], boolean>("put_back"),
  onResume: callable<[], void>("on_resume"),
  checkUpdate: callable<[now: boolean], Found>("check_update"),
  downloadApp: callable<[who: Other | null], Download>("download_app"),
  getBackups: callable<[], { places: Place[]; list: Backup[] }>("get_backups"),
  saveBackup: callable<[place: string, name: string], string | null>("save_backup"),
  restoreBackup: callable<[place: string, name: string, glowy: boolean], boolean>("restore_backup"),
  deleteBackup: callable<[place: string, name: string], boolean>("delete_backup"),
  kidUnlock: callable<[pin: string], Kid & { how: "open" | "wrong" | "wait" }>("unlock"),
  kidLock: callable<[], boolean>("lock"),
  getMakers: callable<[], Maker[]>("get_makers"),
  pickHandheld: callable<[id: string | null], boolean>("pick_handheld"),
  welcomed: callable<[], boolean>("welcomed"),
  checkButtons: callable<[way: string], boolean>("check_buttons"),
  checkHeard: callable<[], boolean>("check_heard"),
  checkShake: callable<[], boolean>("check_shake"),
  checkNames: callable<[names: Record<string, string | null>], boolean>("check_names"),
  checkAnswer: callable<[part: string, ok: boolean, way: string | null], boolean>("check_answer"),
  checkEnd: callable<[], boolean>("check_end"),
  shareReport: callable<[], { path: string | null; url: string | null }>("share_report"),
  closePhone: callable<[], boolean>("close_phone"),
};
