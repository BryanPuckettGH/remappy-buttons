// The short check: what works on this handheld? The app listens and shakes, and the owner says what
// they feel. See py_modules/remappy/check.py.
import { ConfirmModal, Focusable, showModal } from "@decky/ui";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { FaCheck, FaGamepad, FaTimes } from "react-icons/fa";
import { api, vibrates, type State } from "./api";
import { openHelp } from "./help";
import { onStickClick, shakeBySteam } from "./steam";
import { T } from "./strings";
import { Styles } from "./styles";
import { Press } from "./ui";

const C = T.check;
const ASK_MS = 300, READ_MS = 1300;
const CALM_MS = 700;      // a second press was meant for the question before
type Part = "buttons" | "shake";
type Results = Partial<Record<Part, boolean>>;

/** What there is to find out here. */
export function toCheck({ can, handover }: State): Part[] {
  if (handover !== "mine") return [];
  return [...(can.remap ? (["buttons"] as const) : []), ...(can.remap || vibrates(can) ? (["shake"] as const) : [])];
}

function CheckWindow({ state, closeModal, close, end }: { state: State; closeModal?: () => void; close: () => void; end: (results: Results | null) => void }) {
  const parts = useRef(toCheck(state)).current;
  const results = useRef<Results>({}).current;
  const open = useRef(true);
  const [at, setAt] = useState(0);
  const [tries, setTries] = useState(0);             // how many ways did not work
  const [came, setCame] = useState(false);
  const [shook, setShook] = useState<"" | "now" | "done">("");
  const part = parts[at];
  const ways = part === "buttons" ? state.ways : ["system", "steam"];
  const way = ways[tries];

  const since = useRef(0);
  const busy = useRef(false);
  useEffect(() => {
    since.current = Date.now();
    busy.current = false;
  }, [at, tries]);

  const leave = (done: Results | null) => {
    open.current = false;
    (closeModal ?? close)();
    void api.checkEnd().catch(() => undefined).then(() => end(done));
  };
  const next = async (ok: boolean | null) => {
    if (busy.current) return;
    busy.current = true;
    if (ok !== null) {
      results[part] = ok;
      await api.checkAnswer(part, ok, ok ? way : null).catch((e) => console.error("Remappy Buttons: check failed", e));
    }
    if (!open.current) return;
    if (at + 1 >= parts.length) return leave(results);
    setTries(0);
    setCame(false);
    setShook("");
    setAt(at + 1);
  };
  /** That way did not work. Is there another one? */
  const no = () => {
    if (busy.current || came) return;
    if (tries + 1 >= ways.length) return void next(false);
    setShook("");
    setTries(tries + 1);
  };

  useEffect(() => {
    if (part !== "buttons") return;
    let here = true;
    const heard = () => here && setCame(true);
    const stop = onStickClick(heard);
    const ask = async () => {
      if (!(await api.checkButtons(way).catch(() => false))) return here && no();
      while (here) {
        if (await api.checkHeard().catch(() => false)) return heard();
        await new Promise((r) => setTimeout(r, ASK_MS));
      }
    };
    void ask();
    return () => {
      here = false;
      stop();
    };
  }, [part, way]);

  useEffect(() => {
    if (!came) return;
    const timer = setTimeout(() => void next(true), READ_MS);
    return () => clearTimeout(timer);
  }, [came]);

  const shake = async () => {
    if (shook === "now") return;
    setShook("now");
    if (way === "steam" || !(await api.checkShake().catch(() => false))) {
      if (!shakeBySteam()) return void next(tries ? false : null);        // null: nobody here can make it shake, so there is nothing to say
      setTries(1);
      await new Promise((r) => setTimeout(r, READ_MS));
    }
    if (open.current) setShook("done");
  };

  type Answer = [label: ReactNode, press: () => void, on?: boolean];
  const pad = <FaGamepad className={shook === "now" ? "now" : undefined} />;
  const view: { say: string; show?: ReactNode; ask?: string; answers: Answer[] } = {
    buttons: { say: C.buttons, show: <span className={`rb-came${came ? " on" : ""}`}><FaCheck size={22} /></span>, ask: came ? C.came : C.waiting, answers: [[C.nothing, no], [C.skip, () => void next(null)]] as Answer[] },
    shake: shook === "done"
      ? { say: C.shake, show: pad, ask: C.felt, answers: [[C.yes, () => void next(true)], [C.no, no], [C.again, () => void shake()]] as Answer[] }
      : { say: C.shake, show: pad, ask: shook ? C.shaking : " ", answers: [[C.shakeIt, () => void shake(), true], [C.skip, () => void next(null)]] as Answer[] },
  }[part];
  return (
    <ConfirmModal bAlertDialog strTitle={C.title} strOKButtonText={C.stop} onOK={() => leave(null)} onCancel={() => leave(null)} closeModal={() => undefined}>
      <div className="rb rb-scroll">
        <Styles />
        <div className="rb-metric-label" style={{ marginBottom: 8 }}>{C.step(at + 1, parts.length)}</div>
        <div className="rb-say">{tries > 0 && !shook ? `${C.other} ` : ""}{view.say}</div>
        <div className="rb-show">{view.show}</div>
        <div className="rb-big" style={{ textAlign: "center", minHeight: 24 }}>{view.ask}</div>
        {/* The answers keep their places, so the controller does not lose its place either. */}
        <Focusable className="rb-buttons" flow-children="row">
          {view.answers.map(([label, press, on], i) => (
            <Press key={i} first={i === 0} on={on} onPress={() => Date.now() - since.current > CALM_MS && press()}>{label}</Press>
          ))}
        </Focusable>
      </div>
    </ConfirmModal>
  );
}

function ResultWindow({ results, closeModal, close, end }: { results: Results; closeModal?: () => void; close: () => void; end: () => void }) {
  const list = (Object.keys(results) as Part[]).map((part) => ({ part, ok: results[part]! }));
  const bad = list.some(({ ok }) => !ok);
  const leave = () => {
    (closeModal ?? close)();
    end();
  };
  const send = () => {
    leave();
    openHelp();
  };
  return (
    <ConfirmModal bAlertDialog={!bad} strTitle={bad ? C.bad : C.good} strOKButtonText={bad ? C.send : T.done} strCancelButtonText={C.later} onOK={bad ? send : leave} onCancel={leave} closeModal={() => undefined}>
      <div className="rb rb-scroll">
        <Styles />
        {list.map(({ part, ok }) => (
          <div key={part} className="rb-result">
            {ok ? <FaCheck color="#7ee08a" /> : <FaTimes color="#ffb86b" />}
            <span>{C.parts[part]}</span>
            <small>{ok ? C.works : C.fails}</small>
          </div>
        ))}
        <div className="rb-note" style={{ marginTop: 12, fontSize: 13 }}>{bad ? C.badHelp : C.goodHelp}</div>
      </div>
    </ConfirmModal>
  );
}

/** `done`: after it ended, however it did. */
export function openCheck(state: State, done: () => void) {
  const modal: { Close: () => void } = showModal(
    <CheckWindow state={state} close={() => modal.Close()} end={(results) => {
      if (!results || !Object.keys(results).length) return done();
      const last: { Close: () => void } = showModal(<ResultWindow results={results} close={() => last.Close()} end={done} />, window, { strTitle: C.title });
    }} />, window, { strTitle: C.title });
}
