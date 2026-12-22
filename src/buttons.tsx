import { ConfirmModal, DropdownItem, Focusable, showModal } from "@decky/ui";
import { useEffect, useState, type ReactNode } from "react";
import { api, type Pad, type State } from "./api";
import { jobName } from "./jobs";
import { T } from "./strings";
import { Styles } from "./styles";
import { Item, Note, Press, Row, Tabs, Tap, Toggle, type Act } from "./ui";

const B = T.buttons;

function JobModal({ button, now, more, closeModal, close, use }: { button: string; now?: string; more: boolean; closeModal?: () => void; close: () => void; use: (job: string | null) => void }) {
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
        <JobModal button={button} now={state.buttons[button]} more={can.more_jobs} close={() => modal.Close()} use={use} />, window, { strTitle: B.pick(button) });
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
              {can.back[side]?.map((b) => (
                <Tap key={b} className={`rb-tile${state.buttons[b] ? " on" : ""}`} press={() => open(b)}>
                  <span className={`rb-key${state.buttons[b] ? " set" : ""}`}>{b}</span>
                  <span>{jobName(state.buttons[b])}</span>
                </Tap>
              ))}
            </Focusable>
          ))}
        </Focusable>
      </Row>
      <Note>
        {can.more_jobs && B.steam} {can.detach && !can.back.right?.includes("M1") && B.m1}
      </Note>
    </>
  );
}

/** Changes a setting of the controllers, and says so when they did not take it. */
export function usePad(act: Act): [set: (name: keyof Pad, value: string) => void, note: ReactNode] {
  const [failed, setFailed] = useState<keyof Pad | null>(null);
  const set = (name: keyof Pad, value: string) => void act(async () => setFailed((await api.setPad(name, value)) ? null : name));
  return [set, failed && <Note warn>{T.pad.failed} {T.pad.failedWhy[failed]}</Note>];
}

export function PadSettings({ state, act, refresh }: { state: State; act: Act; refresh: () => void }) {
  const P = T.pad;
  const { pad } = state;
  const strength = pad.strength;
  useEffect(() => {
    void api.readPad().then(refresh, () => undefined);      // only looks, so Kid Mode does not mind
  }, []);
  const [set, note] = usePad(act);
  const list = (name: "rumble" | "rumble_style", label: string, names: Record<string, string>) =>
    pad[name] !== undefined && (
      <Row>
        <DropdownItem label={label} rgOptions={Object.entries(names).map(([data, text]) => ({ data, label: text }))} selectedOption={pad[name]} onChange={(o) => set(name, o.data)} />
      </Row>
    );
  const flip = (name: "touchpad" | "touchpad_rumble", label: string) =>
    pad[name] !== undefined && <Toggle label={label} on={pad[name] === "true"} set={(v) => set(name, String(v))} />;
  if (!Object.keys(pad).length) return <Note>{P.missing}</Note>;
  return (
    <>
      {state.game.appid != null && <Note>{P.every}</Note>}
      {note}
      {strength !== undefined && (
        <Row>
          <div className="rb-metric-label" style={{ paddingTop: 6 }}>{P.rumble}</div>
          <Tabs list={Object.entries(P.strengths)} now={strength} pick={(v) => set("strength", v)} />
          <div className="rb-note" style={{ paddingBottom: 6 }}>{strength === "other" && `${P.other}. `}{P.strengthHelp}</div>
        </Row>
      )}
      {list("rumble", P.rumble, P.rumbles)}
      {pad.rumble !== "off" && list("rumble_style", P.style, P.styles)}
      {flip("touchpad", P.touchpad)}
      {pad.touchpad === "true" && flip("touchpad_rumble", P.touchpadRumble)}
    </>
  );
}
