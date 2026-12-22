import { PanelSection, Router, staticClasses } from "@decky/ui";
import { addEventListener, definePlugin, removeEventListener, toaster } from "@decky/api";
import { useCallback, useEffect, useRef, useState } from "react";
import { FaChevronRight, FaGamepad, FaHandPointer, FaSlidersH, FaWaveSquare } from "react-icons/fa";
import { version as BUILT } from "../package.json";
import { openAbout, openWeb, Sisters } from "./about";
import { Advanced } from "./advanced";
import { api, vibrates, type Scope, type State } from "./api";
import { BackButtons, PadSettings } from "./buttons";
import { openCheck, TestCard } from "./check";
import { CoffeeCard } from "./coffee";
import { openPick, openWelcome } from "./handheld";
import { Came, Handover } from "./handover";
import { FirstOne, Unknown } from "./help";
import { Hero } from "./hero";
import { KidBanner, openPin } from "./kid";
import { RemappyLogo } from "./logo";
import { T } from "./strings";
import { ACCENT, Styles } from "./styles";
import { Note, Row, Section, Tap, type Act } from "./ui";
import { isOldPage, justUpdated, replaceOldPage, RestartPage, SafePage, useUpdate } from "./update";

let greetedAt = 0;       // the panel can be closed and opened again behind the welcome window
const GREETED_MS = 30 * 60 * 1000;      // so soon after it, nobody is asked about an update

function Content() {
  const [state, setState] = useState<State | null>(null);
  const [wantGame, setWantGame] = useState<boolean | null>(null);
  // Every game first, unless the running one already has choices of its own.
  const scope: Scope = (wantGame ?? state?.own ?? false) ? "game" : "all";
  const shown = useRef(scope);
  shown.current = scope;
  const refresh = useCallback(async () => {
    try {
      const s = await api.getState(shown.current);
      setState(s);
      return s;
    } catch (e) {
      console.error("Remappy Buttons: no state", e);
      return null;
    }
  }, []);
  useEffect(() => {
    void refresh();
    const timer = setInterval(() => void refresh(), 3000);
    return () => clearInterval(timer);
  }, [refresh, scope]);

  const greet = state?.welcome && !state.kid.locked && !isOldPage(state.version);
  useEffect(() => {
    if (!greet || greetedAt) return;
    greetedAt = Date.now();
    openWelcome(state, refresh);
  }, [greet]);

  const update = useUpdate(!!state && !state.welcome && !state.kid.locked && !isOldPage(state.version) && Date.now() - greetedAt > GREETED_MS);

  if (!state) return <PanelSection><Note>{T.loading}</Note></PanelSection>;
  if (isOldPage(state.version)) return <PanelSection><RestartPage text={T.update.oldPage} /></PanelSection>;

  const { kid, can, device } = state;
  const again = () => void refresh();
  const act: Act = async (work) => {
    if (kid.locked) return openPin(state, again);
    try {
      await work();
    } catch (e) {
      console.error("Remappy Buttons: change failed", e);
    }
    await refresh();
  };
  const locked = kid.locked ? "rb-locked" : undefined;
  const mine = state.handover === "mine";
  const vibration = vibrates(can);
  const about = () => openAbout(state);
  const visit = () => openWeb(T.credit.link);
  return (
    <div className="rb">
      <Styles />
      <PanelSection>
        <KidBanner state={state} refresh={again} />
        {update.available && !kid.locked && update.ui}
        {(can.remap || can.controls.length > 0) && state.rivals.map((r) => (
          <Note key={r.name} warn>{r.name === "Handheld Daemon" ? T.rivalSystem(r.name) : T.rival(r.name, T.rivalWhat[r.controls] ?? r.controls)}</Note>
        ))}
        <Row>
          <Hero state={state} />
        </Row>
        {!mine && state.supported && !can.steam && <Handover state={state} act={act} />}
        <Came came={mine ? state.came : null} can={can} refresh={again} />
        {mine && can.remap && !state.tested && <TestCard open={() => void act(async () => openCheck(state, again))} />}
        {state.supported && device.fits ? <FirstOne state={state} /> : <Unknown picked={device.by_hand ? device.name : null} pick={() => void act(async () => openPick(state, again))} />}
        <div className={locked}>
          {mine && can.remap && <BackButtons state={state} act={act} show={setWantGame} />}
          {mine && can.controls.length > 0 && <Section id="pad" start icon={vibration ? <FaWaveSquare /> : <FaHandPointer />} title={T.pad.title(vibration, can.controls.includes("touchpad"))}>
            <PadSettings state={state} act={act} refresh={again} />
          </Section>}
          <Section id="advanced" icon={<FaSlidersH />} title={T.advanced.title}>
            <Advanced state={state} act={act} refresh={refresh} />
          </Section>
        </div>
        {!update.available && update.ui}
        <Row>
          <Sisters state={state} />
          <Tap className="rb-item" press={about}>
            <RemappyLogo size={38} />
            <span className="grow">
              {T.about.title}
              <small>{T.about.version(state.version)}</small>
            </span>
            <FaChevronRight size={11} style={{ opacity: 0.6 }} />
          </Tap>
        </Row>
        <Row>
          <Tap className="rb-credit" press={visit}>
            {T.credit.by}
            <small>{T.credit.link}</small>
          </Tap>
        </Row>
        <Row>
          <CoffeeCard />
        </Row>
      </PanelSection>
    </div>
  );
}

function runningGame(): { appid: number | null; name: string | null } {
  try {
    const app = Router.MainRunningApp;
    return app ? { appid: Number(app.appid), name: app.display_name ?? null } : { appid: null, name: null };
  } catch {
    return { appid: null, name: null };
  }
}

export default definePlugin(() => {
  const icon = <FaGamepad />;

  // Follow the running game while the menu is closed. Steam sometimes reports "no
  // game" for a few seconds, so a game counts as closed after 10 seconds without it.
  let last: number | null | undefined;
  let missing = 0;
  const gameTimer = setInterval(() => {
    const g = runningGame();
    if (g.appid == null && last != null && ++missing < 5) return;
    missing = 0;
    if (g.appid === last) return;
    api.setRunningGame(g.appid, g.name).then(
      () => {
        last = g.appid;
      },
      (e) => console.error("Remappy Buttons: game change failed", e),
    );
  }, 2000);

  const updated = justUpdated();
  const stopReplacing = replaceOldPage((replaced) => {
    if (updated || replaced) toaster.toast({ title: T.name, body: T.update.done(BUILT), icon });
  });

  const lost = addEventListener<[back: boolean]>("remappy_controllers_lost", (back) => {
    toaster.toast({ title: T.name, body: back ? T.reconnect.wasLost : T.reconnect.isLost, icon });
  });

  let hook: { unregister: () => void } | undefined;
  try {
    type Register = (cb: () => void) => { unregister: () => void };
    const sys = (window as unknown as { SteamClient?: { System?: Record<string, Register | undefined> } }).SteamClient?.System;
    hook = sys?.RegisterForOnResumeFromSuspend?.(() => void api.onResume());
  } catch (e) {
    console.warn("Remappy Buttons: cannot tell when the device wakes up", e);
  }

  return {
    name: T.name,
    titleView: (
      <div className={staticClasses.Title} style={{ display: "flex", alignItems: "center", gap: 8 }}>
        <span style={{ color: ACCENT, display: "inline-flex" }}>{icon}</span>
        {T.name}
      </div>
    ),
    content: (
      <SafePage>
        <Content />
      </SafePage>
    ),
    icon,
    onDismount() {
      clearInterval(gameTimer);
      stopReplacing();
      removeEventListener("remappy_controllers_lost", lost);
      hook?.unregister();
    },
  };
});
