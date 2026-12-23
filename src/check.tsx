// The test of this handheld: every back button once, then their jobs, then the vibration. The app
// listens and shakes, and the owner says what they feel. See py_modules/remappy/check.py.
import { ConfirmModal, Focusable, showModal } from "@decky/ui";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { FaCheck, FaChevronRight, FaGamepad, FaHandPointer, FaTimes } from "react-icons/fa";
import { api, vibrates, type State } from "./api";
import { usePad } from "./buttons";
import { openHelp } from "./help";
import { buttonName, Picture, useHeld } from "./picture";
import { onStickClick, shake, shakeBySteam } from "./steam";
import { T } from "./strings";
import { Styles } from "./styles";
import { Press, Row, Tabs, Tap, type Act } from "./ui";

const C = T.check;
const ASK_MS = 300, READ_MS = 1300, SEEN_MS = 700;
const CALM_MS = 700;      // a second press was meant for the question before
const LATE_MS = 1500;     // a job that has not arrived by then does not arrive
type Part = "buttons" | "shake" | "levels";
type Step = { ask: string } | "job" | "levels" | "shake" | "save";
type Names = Record<string, string | null>;
type Results = Partial<Record<Part, { ok: boolean; way: string | null }>>;

const backs = ({ can }: State) => [...(can.back.left ?? []), ...(can.back.right ?? [])];

/** What there is to find out here. */
export function toCheck(state: State): Step[] {
  const { can, handover, pad } = state;
  if (handover !== "mine") return [];
  const levels = pad.rumble !== undefined || pad.strength !== undefined;
  return [...(can.remap && backs(state).length ? [...backs(state).map((ask) => ({ ask })), "job" as const] : []), ...(can.remap || vibrates(can) ? [levels ? ("levels" as const) : ("shake" as const)] : [])];
}

/** Where is it? Only a Legion Go has the names written on the buttons. */
function where({ can, device }: State, b: string): string {
  const side = can.back.left?.includes(b) ? "left" : "right";
  if (device.id === "go1" && b === "M3") return C.where.beside;
  if (device.id === "go1" || device.id === "go2") return b === "M2" || b === "M1" ? C.where.edge : C.where[side];
  const some = can.back[side] ?? [];
  return some.length !== 2 ? C.where[side] : C.where[`${side}${some[0] === b ? "Upper" : "Lower"}`];
}

function CheckWindow({ state, closeModal, close, end }: { state: State; closeModal?: () => void; close: () => void; end: () => void }) {
  const steps = useRef<Step[]>([...toCheck(state), "save"]).current;
  const all = useRef(backs(state)).current;
  const open = useRef(true);
  const [at, setAt] = useState(0);
  const [names, setNames] = useState<Names>({});
  const [results, setResults] = useState<Results>({});
  const [tries, setTries] = useState(0);             // how many ways did not work
  const [came, setCame] = useState(false);
  const [hint, setHint] = useState<string | null>(null);
  const [doubt, setDoubt] = useState<string | null>(null);      // the other name under which a button arrived
  const [shook, setShook] = useState<"" | "now" | "done">("");
  const [felt, setFelt] = useState<string[]>([]);
  const [live, setLive] = useState(state);
  const step = steps[at];
  const asked = typeof step === "object" ? step.ask : null;
  const stage = typeof step === "object" ? "names" : step;
  const ways = stage === "job" ? state.ways : ["system", "steam"];
  const way = ways[tries];

  const since = useRef(0);
  const busy = useRef(false);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  const calm = () => Date.now() - since.current > CALM_MS;
  useEffect(() => {
    since.current = Date.now();
    busy.current = false;
    return () => clearTimeout(timer.current);
  }, [at, tries]);

  const go = (to: number) => {
    setTries(0);
    setCame(false);
    setHint(null);
    setDoubt(null);
    setShook("");
    setFelt([]);
    setAt(to);
  };
  const leave = (then?: () => void) => {
    open.current = false;
    (closeModal ?? close)();
    void api.checkEnd().catch(() => undefined).then(() => (end(), then?.()));
  };
  const back = () => (doubt ? setDoubt(null) : at > 0 ? go(at - 1) : leave());
  /** Shows for a moment that it worked, and goes on. */
  const right = (ms: number) => {
    if (busy.current) return;
    busy.current = true;
    setCame(true);
    setHint(null);
    setDoubt(null);
    timer.current = setTimeout(() => open.current && go(at + 1), ms);
  };
  const answer = (part: Part, ok: boolean | null) => {
    if (busy.current && part !== "buttons") return;
    setResults(({ [part]: _, ...others }) => (ok === null ? others : { ...others, [part]: { ok, way: ok ? way ?? null : null } }));
    if (part !== "buttons" || !ok) go(at + 1);
  };
  const name = (b: string, is: string | null) => {
    setNames((now) => ({ ...now, [b]: is }));
    is === null ? go(at + 1) : right(SEEN_MS);
  };
  const lost = (b: string) => {
    setNames(({ [b]: _, ...others }) => others);
    go(at + 1);
  };
  /** That way did not work. Is there another one? */
  const no = (part: "buttons" | "shake") => {
    if (busy.current || came) return;
    if (tries + 1 >= ways.length) return answer(part, false);
    setShook("");
    setTries(tries + 1);
  };

  const held = useHeld([], (b) => {
    if (busy.current) return;
    if (stage === "job" && all.includes(b)) {
      clearTimeout(timer.current);
      timer.current = setTimeout(() => no("buttons"), LATE_MS);
    }
    if (asked === null) return;
    if (b === asked) return name(asked, b);
    if (!all.includes(b)) {
      if (!/^(up|down|left|right)$/.test(b) && calm()) setHint(C.wrong(buttonName(b, state.can), asked));      // the arrows only look for an answer here
      return;
    }
    const twice = all.find((x) => x !== asked && names[x] === b);
    if (twice) return setHint(C.twice(twice, asked));
    setHint(null);
    setDoubt(b);
  });

  useEffect(() => {
    if (stage !== "names" && stage !== "job") return void api.checkEnd().catch(() => undefined);
    let here = true;
    const heard = () => {
      if (!here || stage !== "job") return;
      clearTimeout(timer.current);
      setResults((r) => ({ ...r, buttons: { ok: true, way } }));
      right(READ_MS);
    };
    const stop = stage === "job" ? onStickClick(heard) : undefined;
    const listen = async () => {
      if (!(await api.checkButtons(stage === "names" ? "names" : way).catch(() => false)) && stage === "job") return here && no("buttons");
      while (here) {
        if (await api.checkHeard().catch(() => false)) heard();
        await new Promise((r) => setTimeout(r, ASK_MS));
      }
    };
    void listen();
    return () => {
      here = false;
      stop?.();
    };
  }, [stage, way]);

  const act: Act = async (work) => {
    await work();
    await api.getState("all").then(setLive, () => undefined);
  };
  const pad = usePad(act, live);
  const level = live.pad.rumble !== undefined ? "rumble" : "strength";
  const tremble = async () => {
    if (shook === "now") return;
    setShook("now");
    if (way === "steam" ? !shakeBySteam() : !(await shake())) return answer("shake", tries ? false : null);        // nobody here can make it shake
    if (way === "steam") await new Promise((r) => setTimeout(r, READ_MS));
    if (open.current) setShook("done");
  };

  const save = async (then?: () => void) => {
    if (busy.current) return;
    busy.current = true;
    if (Object.keys(names).length) await api.checkNames(names).catch((e) => console.error("Remappy Buttons: names not saved", e));
    for (const part of Object.keys(results) as Part[]) {
      const { ok, way: how } = results[part]!;
      await api.checkAnswer(part, ok, how).catch((e) => console.error("Remappy Buttons: test not saved", e));
    }
    leave(then);
  };
  const bad = all.some((b) => !names[b] && steps.some((s) => typeof s === "object" && s.ask === b)) || Object.values(results).some((r) => !r.ok);

  type Answer = [label: ReactNode, press: () => void, on?: boolean];
  const goBack: Answer[] = at > 0 ? [[C.back, back]] : [];
  const view: { say: ReactNode; text?: ReactNode; answers: Answer[] } =
    asked !== null
      ? doubt
        ? { say: C.mixed(doubt, asked), answers: [[C.remember, () => name(asked, doubt), true], [C.again, () => setDoubt(null)]] }
        : { say: C.press(asked), text: came ? C.came : hint ?? where(state, asked), answers: [...goBack, [C.dead, () => name(asked, null)], [C.lost, () => lost(asked)]] }
      : stage === "job"
        ? { say: tries ? C.jobOther : C.job, text: came ? C.came : C.waiting, answers: [...goBack, [C.nothing, () => no("buttons")], [C.skip, () => answer("buttons", null)]] }
        : stage === "levels"
          ? { say: C.levels, text: pad.shaking ? C.shaking : pad.busy ? T.loading : felt.length > 1 ? C.differ : " ",
              answers: felt.length > 1 ? [...goBack, [C.differs, () => answer("levels", true)], [C.same, () => answer("levels", false)], [C.numb, () => answer("shake", false)]] : [...goBack, [C.skip, () => answer("levels", null)]] }
          : stage === "shake"
            ? { say: tries && !shook ? C.jobOther : C.shake, text: shook === "done" ? C.felt : shook ? C.shaking : " ",
                answers: shook === "done" ? [[C.yes, () => answer("shake", true)], [C.no, () => no("shake")], [C.again, () => void tremble()]] : [[C.shakeIt, () => void tremble(), true], ...goBack, [C.skip, () => answer("shake", null)]] }
            : { say: bad ? C.bad : C.good, answers: [...goBack, [C.restart, () => (setNames({}), setResults({}), go(0))], ...(bad ? [[C.send, () => void save(openHelp)] as Answer] : [])] };
  const line = (key: string, ok: boolean, title: ReactNode, text: string) => (
    <div key={key} className="rb-result">
      {ok ? <FaCheck color="#7ee08a" /> : <FaTimes color="#ffb86b" />}
      <span>{title}</span>
      <small>{text}</small>
    </div>
  );
  const saving = stage === "save";
  return (
    <ConfirmModal bAlertDialog strTitle={C.title} strOKButtonText={saving ? C.save : C.stop} onOK={() => (saving ? void save() : leave())} onCancel={back} closeModal={() => undefined}>
      <div className="rb rb-scroll">
        <Styles />
        {!saving && <div className="rb-metric-label" style={{ marginBottom: 6 }}>{C.step(at + 1, steps.length - 1)}</div>}
        {stage === "names" || stage === "job" ? (
          // It can be pressed, so that a press of A lands here and answers nothing by mistake.
          <Tap className="rb-ask" first press={() => undefined}>
            <Picture state={state} held={held} ask={asked ?? undefined} done={Object.keys(names).filter((b) => names[b])} />
            <div className="grow">
              <div className="rb-big">{view.say}</div>
              <div className={`rb-say${came ? " came" : hint ? " hint" : ""}`}>{came && <FaCheck size={13} />} {view.text}</div>
            </div>
          </Tap>
        ) : (
          <>
            <div className="rb-say">{view.say}</div>
            {stage === "levels" && <Tabs list={Object.entries(level === "rumble" ? T.pad.rumbles : T.pad.strengths)} now={pad.busy?.name === level ? pad.busy.value : live.pad[level]}
              pick={(v) => (setFelt((f) => (v === "off" || f.includes(v) ? f : [...f, v])), pad.set(level, v))} />}
            {stage === "shake" && <div className="rb-show"><FaGamepad className={shook === "now" ? "now" : undefined} /></div>}
            {saving ? (
              <div style={{ marginTop: 8 }}>
                <div className="rb-found">{(state.can.remap ? all : []).map((b) => line(b, !!names[b], b, !(b in names) ? C.lostIs : names[b] === null ? C.deadIs : names[b] === b ? C.found : C.swapped(names[b]!)))}</div>
                {(Object.keys(results) as Part[]).map((part) => line(part, results[part]!.ok, C.parts[part], results[part]!.ok ? C.works : part === "levels" ? C.same : C.fails))}
                <div className="rb-note" style={{ marginTop: 8, fontSize: 13 }}>{bad ? C.badHelp : C.goodHelp}{all.some((b) => !names[b]) && ` ${C.leftOut}`}</div>
              </div>
            ) : <div className="rb-big" style={{ textAlign: "center", minHeight: 24 }}>{view.text}</div>}
            {stage === "levels" && pad.note}
          </>
        )}
        {/* The answers keep their places, so the controller does not lose its place either. */}
        <Focusable className="rb-buttons" flow-children="row">
          {view.answers.map(([label, press, on], i) => (
            <Press key={i} on={on} onPress={() => calm() && !came && press()}>{label}</Press>
          ))}
        </Focusable>
      </div>
    </ConfirmModal>
  );
}

/** `done`: after it ended, however it did. */
export function openCheck(state: State, done: () => void) {
  const modal: { Close: () => void } = showModal(<CheckWindow state={state} close={() => modal.Close()} end={done} />, window, { strTitle: C.title });
}

/** In the panel, until the owner has gone through the buttons once. */
export const TestCard = ({ open }: { open: () => void }) => (
  <Row>
    <Tap className="rb-item on" press={open}>
      <FaHandPointer size={15} color="#62dfa0" />
      <span className="grow">{C.title}<small>{C.card}</small></span>
      <FaChevronRight size={11} style={{ opacity: 0.6 }} />
    </Tap>
  </Row>
);
