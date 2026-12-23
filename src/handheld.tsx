// Which handheld this is: the welcome, and picking it by hand when the app does not recognize it.
import { FaClipboardCheck, FaGamepad, FaSlidersH, FaTabletAlt, FaUndo, FaWaveSquare } from "react-icons/fa";
import { api, vibrates, type State } from "./api";
import { openCheck, toCheck } from "./check";
import { RemappyLogo } from "./logo";
import { openPickWindow } from "./pickwindow";
import { T } from "./strings";
import { ACCENT, ACCENT_SOFT } from "./styles";
import { Group, Item, Row, type Act } from "./ui";
import { openWelcomeWindow, type WelcomeApp } from "./welcomewindow";

const H = T.handheld;

/** Asks the app again, and gives what it said. */
export type Refresh = () => Promise<State | null>;

export function openPick({ device }: State, done: () => void, closed?: () => void) {
  openPickWindow({
    accent: ACCENT, accentSoft: ACCENT_SOFT, now: { id: device.id, by_hand: device.by_hand, found: device.found },
    makers: api.getMakers, pick: api.pickHandheld, done, closed,
  });
}

/** The main parts of the panel, with the names they have there. */
function tour({ can }: State): WelcomeApp["parts"] {
  return [
    ...(can.remap ? [{ icon: <FaGamepad />, title: T.buttons.title, text: T.buttons.about }] : can.steam ? [{ icon: <FaGamepad />, title: T.buttons.title, text: T.status.deck }] : []),
    ...(can.controls.length ? [{ icon: <FaWaveSquare />, title: T.pad.title(vibrates(can), can.controls.includes("touchpad")), text: H.controls }] : []),
    { icon: <FaSlidersH />, title: T.advanced.title, text: H.advanced },
  ];
}

export function openWelcome(state: State, refresh: Refresh) {
  const { device } = state;
  const again = () => void refresh().then((next) => openWelcome(next ?? state, refresh));
  const done = () => void api.welcomed().then(refresh, () => undefined);
  openWelcomeWindow({
    title: T.welcome.title(T.name), logo: <RemappyLogo size={84} />, accent: ACCENT, accentSoft: ACCENT_SOFT,
    handheld: { name: device.id && device.name, calls: device.name, by_hand: device.by_hand },
    asked: state.asked && device.id !== null,
    pick: () => openPick(state, again, again),
    parts: tour(state),
    test: toCheck(state).length ? { title: T.check.title, text: T.check.about, start: T.check.start, later: T.check.later, go: () => openCheck(state, () => void refresh()) } : undefined,
    done,
  });
}

/** Under Advanced. Most people never need it. */
export function HandheldGroup({ state, act, refresh }: { state: State; act: Act; refresh: Refresh }) {
  const { device, check } = state;
  const answers = Object.values(check);
  const again = () => void refresh();
  return (
    <Group title={H.title}>
      <Row>
        <Item opens icon={<FaTabletAlt size={14} color={ACCENT} />} title={device.id ? device.name : T.unknown.nameless} text={device.by_hand ? H.byHand : device.id ? H.byItself : H.pick}
          press={() => void act(async () => openPick(state, again))} />
        {toCheck(state).length > 0 && (
          <Item opens icon={<FaClipboardCheck size={15} color={ACCENT} />} title={T.check.open} text={!answers.length ? T.check.openHelp : answers.includes(false) ? T.check.openBad : T.check.openGood}
            press={() => void act(async () => openCheck(state, again))} />
        )}
        {state.left_out && <Item icon={<FaUndo size={13} color={ACCENT} />} title={T.buttons.bringBack} text={T.buttons.bringBackHelp} press={() => void act(() => api.bringBack())} />}
      </Row>
    </Group>
  );
}
