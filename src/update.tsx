import { ButtonItem, PanelSection } from "@decky/ui";
import { Component, useEffect, useState, type ReactNode } from "react";
import { api, type Installed, type Other } from "./api";
import { tellJokes, type DeckyEvents } from "./funny";
import { RemappyLogo } from "./logo";
import { T } from "./strings";
import { ACCENT, ACCENT_SOFT } from "./styles";
import CHANGES from "../changes.json";
import { version as BUILT } from "../package.json";
import { Note, Row } from "./ui";
import { isSkipped, offerUpdate, openUpdateWindow, type UpdateApp } from "./updatewindow";

const INSTALL = 0; // Decky's numbers for its install window
const UPDATE = 2;

/** Decky's own installer, the one behind its store. It asks for confirmation, swaps
 * the files and restarts only this plugin. It is not an official plugin API. */
type DeckyBackend = DeckyEvents & { call: (route: string, ...args: unknown[]) => Promise<unknown> };

/** This app, or another one of ours. Gives the code of what went wrong, or null. */
export async function install(who: Other | null = null): Promise<string | null> {
  const file = await api.downloadApp(who);
  if (file.error !== undefined) return file.error;
  const decky = (window as unknown as { DeckyBackend?: DeckyBackend }).DeckyBackend;
  if (!decky?.call) return "failed";
  const hush = tellJokes(decky, file.name, () => deckyState()?.publicState().plugins.some((p) => p.name === file.name && p.version === file.version) ?? true);
  try {
    await decky.call("utilities/install_plugin", `file://${file.path}`, file.name, file.version, file.hash, file.again ? UPDATE : INSTALL);
  } catch (e) {
    hush();
    throw e;
  }
  return null;
}

type Loaded = { name: string; version?: string };
type DeckyState = {
  publicState: () => { activePlugin: Loaded | null; plugins: Loaded[] };
  setActivePlugin: (name: string) => void;
  closeActivePlugin: () => void;
};

const deckyState = () => (window as unknown as { DeckyPluginLoader?: { deckyState?: DeckyState } }).DeckyPluginLoader?.deckyState;

/** Shows another app's page in Decky. False: it is not running. */
function openSister(name: string): boolean {
  try {
    const state = deckyState();
    if (!state?.publicState().plugins.some((p) => p.name === name)) return false;
    state.setActivePlugin(name);
    return true;
  } catch (e) {
    console.warn("Remappy Buttons: could not open the other app", e);
    return false;
  }
}

/** Decky keeps showing the old page after an update, even when the menu is closed and
 * opened again. The new version calls this when it loads: if the old page is open, it is
 * closed first, which also clears an error it may show, and the new one is opened. */
export function replaceOldPage(done: (replaced: boolean) => void, tries = 20) {
  let again: ReturnType<typeof setTimeout> | undefined;
  const timer = setInterval(() => {
    let replaced = false;
    try {
      const state = deckyState();
      const { activePlugin, plugins } = state?.publicState() ?? { activePlugin: null, plugins: [] };
      const mine = plugins.find((p) => p.name === T.name);
      const old = activePlugin?.name === T.name;
      if (state && old && mine && mine !== activePlugin) {
        state.closeActivePlugin();
        replaced = true;
        again = setTimeout(() => state.setActivePlugin(T.name), 200);
      } else if (old && --tries > 0) return;   // the new page is not in Decky's list yet
    } catch (e) {
      console.warn("Remappy Buttons: could not replace the old page", e);
    }
    clearInterval(timer);
    done(replaced);
  }, 500);
  return () => {
    clearInterval(timer);
    clearTimeout(again);
  };
}

/** True once after each update, on the first start of the new version. */
export function justUpdated(): boolean {
  const key = "remappy-buttons-version";
  try {
    const before = localStorage.getItem(key);
    localStorage.setItem(key, BUILT);
    return before !== null && before !== BUILT;
  } catch {
    return false;
  }
}

function restartSteam() {
  type User = { StartRestart?: (force: boolean) => void };
  (window as unknown as { SteamClient?: { User?: User } }).SteamClient?.User?.StartRestart?.(false);
}

/** Instead of the panel, when only a restart helps. */
export const RestartPage = ({ text }: { text: string }) => (
  <>
    <Note warn>{text}</Note>
    <Row>
      <ButtonItem layout="below" description={T.update.restartHelp} onClick={restartSteam}>
        {T.update.restart}
      </ButtonItem>
    </Row>
  </>
);

/** Keeps a mistake in our own screens away from Decky's error page, whose buttons
 * include removing the plugin. */
export class SafePage extends Component<{ children: ReactNode }, { broken: boolean }> {
  state = { broken: false };
  static getDerivedStateFromError() {
    return { broken: true };
  }
  componentDidCatch(e: unknown) {
    console.error("Remappy Buttons: the page could not be shown", e);
  }
  render() {
    return this.state.broken ? (
      <PanelSection>
        <RestartPage text={T.update.broken} />
      </PanelSection>
    ) : (
      this.props.children
    );
  }
}

/** The backend is newer than these screens: the page above was not replaced. */
export const isOldPage = (running: string) => /^\d+\.\d+\.\d+$/.test(running) && running !== BUILT;

export const explain = (error: string) => T.update.errors[error] ?? T.update.failed;

const UPDATES: UpdateApp = {
  name: T.name,
  version: BUILT,
  logo: <RemappyLogo size={52} />,
  accent: ACCENT,
  accentSoft: ACCENT_SOFT,
  history: CHANGES,
  check: () => api.checkUpdate(true),
  install: async () => {
    const problem = await install();
    return problem && explain(problem);
  },
  explain,
};

/** At the top when there is a new version, otherwise a quiet button at the bottom. Both
 * open the same window, and with `offer` it also comes by itself. */
export function useUpdate(offer: boolean) {
  const [latest, setLatest] = useState<string | null>(null);
  const onSkip = () => setLatest(null);
  useEffect(() => {
    let here = true;
    let again: ReturnType<typeof setTimeout> | undefined;
    // Right after sleep there is often no Wi-Fi yet, so one try is not enough. Not for longer than
    // a minute: later, a window that comes by itself would only be in the way.
    const look = async (tries: number) => {
      const r = await api.checkUpdate(false).catch(() => null);
      if (!here) return;
      if (r) setLatest(r.available && !isSkipped(T.name, r.latest) ? r.latest : null);
      if ((!r || r.error) && tries > 1) again = setTimeout(() => void look(tries - 1), 10_000);
    };
    void look(6);
    return () => {
      here = false;
      clearTimeout(again);
    };
  }, []);
  useEffect(() => {
    if (!offer || latest === null) return;
    let here = true;
    void offerUpdate({ ...UPDATES, onSkip }, latest, () => here);
    return () => void (here = false);
  }, [offer, latest]);
  return {
    available: latest !== null,
    ui: (
      <Row>
        <ButtonItem layout="below" onClick={() => openUpdateWindow({ ...UPDATES, onSkip })}>
          {latest === null ? T.update.check : T.update.install(latest)}
        </ButtonItem>
      </Row>
    ),
  };
}

/** "Get it" or "Open" for another app. `before` makes room for what opens. */
export function useSister(who: Other, there: Installed, before?: () => void) {
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<string | null>(null);
  const S = T.sisters;
  const press = async () => {
    if (busy || (there && !there.on)) return;
    if (there) {
      before?.();
      if (!openSister(there.name)) setNote(T.update.failed);
      return;
    }
    setBusy(true);
    setNote(null);
    try {
      const problem = await install(who);
      setNote(problem && explain(problem));
      if (problem === null) before?.();      // Decky's own window is open now
    } catch (e) {
      console.error("Remappy Buttons: install failed", e);
      setNote(T.update.failed);
    }
    setBusy(false);
  };
  return { press: () => void press(), note, label: busy ? S.getting : !there ? S.get : there.on ? S.open : S.off };
}
