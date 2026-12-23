import { ConfirmModal, Focusable, showModal } from "@decky/ui";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { FaWaveSquare } from "react-icons/fa";
import { api, type Pad, type State } from "./api";
import { jobName } from "./jobs";
import { sideOf } from "./picture";
import { shake } from "./steam";
import { T } from "./strings";
import { ACCENT, Styles } from "./styles";
import { Item, Note, Press, Row, Tabs, Tap, Toggle, type Act } from "./ui";

const B = T.buttons;

function JobModal({ button, now, more, closeModal, close, use, gone }: { button: string; now?: string; more: boolean; closeModal?: () => void; close: () => void; use: (job: string | null) => void; gone: () => void }) {
  const leave = closeModal ?? close;
  const pick = (job: string | null) => {
    leave();
    use(job);
  };
  return (
    <ConfirmModal bAlertDialog strTitle={B.pick(button)} strOKButtonText={T.cancel} onOK={leave} onCancel={leave} closeModal={() => undefined}>
      <div className="rb rb-scroll">
        <Styles />
        <Focusable className="rb-buttons" flow-children="row">
          <Press on={!now} onPress={() => pick(null)}>{`${B.normal}: ${B.normalHelp.toLowerCase()}`}</Press>
          {more && <Press on={now === "nothing"} onPress={() => pick("nothing")}>{B.nothing}</Press>}
          <Press onPress={() => (leave(), gone())}>{B.gone(button)}</Press>
        </Focusable>
        {B.jobs.filter(([, jobs]) => more || jobs[0][0] !== "steam").map(([group, jobs]) => (
          <div key={group}>
            <div className="rb-metric-label">{group}</div>
            <Focusable className={jobs[0][0] === "steam" ? "rb-buttons" : "rb-jobs"} flow-children="grid">
              {jobs.map(([id, name]) => (
                <Press key={id} on={now === id} onPress={() => pick(id)}>
                  {name}
                </Press>
              ))}
            </Focusable>
          </div>
        ))}
      </div>
    </ConfirmModal>
  );
}

/** For every game, or for the one that is running. */
function ScopeChoice({ state, show, act }: { state: State; show: (game: boolean) => void; act: Act }) {
  const { appid } = state.game;
  if (appid == null) return null;
  const name = state.game.name || T.scope.nameless;
  const game = state.scope === "game";
  return (
    <>
      <Row>
        <Tabs list={[["all", T.scope.all], ["game", <span className="rb-clip">{name}</span>]]} now={state.scope} pick={(s) => show(s === "game")} />
        {game && <div className="rb-note" style={{ paddingBottom: 6 }}>{state.own ? T.scope.own(name) : T.scope.follows(name)}</div>}
      </Row>
      {game && state.own && (
        <Row>
          <Item title={T.scope.like} press={() => void act(() => api.forgetGame(String(appid)))} />
        </Row>
      )}
    </>
  );
}

export function BackButtons({ state, act, show }: { state: State; act: Act; show: (game: boolean) => void }) {
  const { can } = state;
  const open = (button: string) =>
    void act(async () => {
      const use = (job: string | null) => void act(async () => {
        await api.setButton(button, job, state.scope, state.game.appid);     // a missing answer is shown below, not here
      });
      const modal: { Close: () => void } = showModal(
        <JobModal button={button} now={state.buttons[button]} more={can.more_jobs} close={() => modal.Close()} use={use} gone={() => void act(() => api.leaveOut(button))} />, window, { strTitle: B.pick(button) });
    });
  return (
    <>
      <Row><div className="rb-title">{B.title}</div></Row>
      <ScopeChoice state={state} show={show} act={act} />
      {!state.buttons_ok && <Note warn>{can.detach ? B.failed : B.again}</Note>}
      <Row>
        <Focusable className="rb-sides" flow-children="row">
          {(["left", "right"] as const).map((side) => (
            <Focusable key={side} className="rb-side" flow-children="column">
              <div className="rb-metric-label">{(can.detach ? B.sides : B.plain)[side]}</div>
              {sideOf(can, side).map((b) => can.twins[b] ? (
                <div key={b} className="rb-tile rb-twin"><span className="rb-key">{b}</span><span>{B.same(jobName(can.twins[b]))}</span></div>
              ) : (
                <Tap key={b} className={`rb-tile${state.buttons[b] ? " on" : ""}`} press={() => open(b)}>
                  <span className={`rb-key${state.buttons[b] ? " set" : ""}`}>{b}</span>
                  <span>{jobName(state.buttons[b])}</span>
                </Tap>
              ))}
            </Focusable>
          ))}
        </Focusable>
      </Row>
      {can.back.right?.length ? Object.entries(can.twins).map(([b, other]) => <Note key={b}>{B.sameHelp(b, jobName(other))}</Note>) : null}
      <Note>
        {can.more_jobs && B.steam}
      </Note>
    </>
  );
}

const SHAKES = ["rumble", "rumble_style", "strength"] as const;
const BUZZ_MS = 1600;     // Lenovo's controllers buzz by themselves after such a change, always the same way

export type SetPad = {
  set: (name: keyof Pad, value: string) => void;
  /** What is being changed right now: the new choice shows at once. */
  busy: { name: keyof Pad; value: string } | null;
  shaking: boolean;
  feel: () => void;
  note: ReactNode;
};
/** Changes a setting of the controllers. A vibration can be felt right away, and when they did not take it, it says so. */
export function usePad(act: Act, state: State): SetPad {
  const [failed, setFailed] = useState<keyof Pad | null>(null);
  const [busy, setBusy] = useState<SetPad["busy"]>(null);
  const [shaking, setShaking] = useState(false);
  const working = useRef(false);
  const tremble = async () => {
    setShaking(true);
    await shake();
    setShaking(false);
  };
  const alone = (work: () => Promise<void>) => void act(async () => {
    if (working.current) return;
    working.current = true;
    try {
      await work();
    } finally {
      working.current = false;
      setBusy(null);
      setShaking(false);
    }
  });
  const set = (name: keyof Pad, value: string) => alone(async () => {
    setBusy({ name, value });
    setFailed(null);
    const ok = await api.setPad(name, value);
    setFailed(ok ? null : name);
    if (!ok || !SHAKES.includes(name as "rumble") || value === "off") return;
    if (state.can.controls.includes("rumble")) await new Promise((r) => setTimeout(r, BUZZ_MS));
    await tremble();
  });
  const names = failed && (failed === "rumble" ? T.pad.rumbles : failed === "rumble_style" ? T.pad.styles : failed === "strength" ? T.pad.strengths : null);
  const kept = failed && names?.[state.pad[failed] ?? ""];
  return {
    set, busy, shaking, feel: () => alone(tremble),
    note: failed && !busy && <Note warn>{T.pad.failed} {kept && T.pad.kept(kept)} {T.pad.failedWhy[failed]}</Note>,
  };
}

/** How strong, and how it feels. Also used in the test. */
export function Vibration({ state, pad: p }: { state: State; pad: SetPad }) {
  const P = T.pad;
  const { pad } = state;
  const now = (name: keyof Pad) => (p.busy?.name === name ? p.busy.value : pad[name]);
  const level = (["rumble", "strength"] as const).find((name) => pad[name] !== undefined);
  if (!level) return null;
  const levels = level === "rumble" ? P.rumbles : P.strengths;
  return (
    <>
      <Row>
        <div className="rb-metric-label" style={{ paddingTop: 6 }}>{P.rumble}</div>
        <Tabs list={Object.entries(levels)} now={now(level)} pick={(v) => p.set(level, v)} />
        {level === "strength" && <div className="rb-note" style={{ paddingBottom: 6 }}>{pad.strength === "other" && `${P.other}. `}{P.strengthHelp}</div>}
      </Row>
      {pad.rumble_style !== undefined && now(level) !== "off" && (
        <Row>
          <div className="rb-metric-label" style={{ paddingTop: 6 }}>{P.style}</div>
          <Focusable className="rb-styles" flow-children="grid">
            {Object.entries(P.styles).map(([id, name]) => <Press key={id} on={now("rumble_style") === id} onPress={() => p.set("rumble_style", id)}>{name}</Press>)}
          </Focusable>
          <div className="rb-note" style={{ paddingBottom: 6 }}>{P.styleHelp}</div>
        </Row>
      )}
      {now(level) !== "off" && (
        <Row>
          <Item icon={<FaWaveSquare size={13} color={ACCENT} />} title={p.shaking ? T.check.shaking : p.busy ? T.loading : P.feelIt} press={p.feel} />
        </Row>
      )}
    </>
  );
}

export function PadSettings({ state, act, refresh }: { state: State; act: Act; refresh: () => void }) {
  const P = T.pad;
  const { pad } = state;
  useEffect(() => {
    void api.readPad().then(refresh, () => undefined);      // only looks, so Kid Mode does not mind
  }, []);
  const p = usePad(act, state);
  const flip = (name: "touchpad" | "touchpad_rumble", label: string) =>
    pad[name] !== undefined && <Toggle label={label} on={pad[name] === "true"} set={(v) => p.set(name, String(v))} />;
  if (!Object.keys(pad).length) return <Note>{P.missing}</Note>;
  return (
    <>
      {state.game.appid != null && <Note>{P.every}</Note>}
      {p.note}
      <Vibration state={state} pad={p} />
      {flip("touchpad", P.touchpad)}
      {pad.touchpad === "true" && flip("touchpad_rumble", P.touchpadRumble)}
    </>
  );
}
