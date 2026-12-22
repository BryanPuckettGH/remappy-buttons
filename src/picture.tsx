// The drawn handheld. Its screen shows every back button, and whatever is pressed lights up.
import { addEventListener, removeEventListener } from "@decky/api";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { FaCheck } from "react-icons/fa";
import { api, type State } from "./api";
import { jobName } from "./jobs";
import { Shell, shapeOf } from "./shapes";
import { T } from "./strings";

const HERE_MS = 2500;      // so long as it hears from us, the app listens for the buttons

/** What is pressed now. `pressed` is called once for each press. */
export function useHeld(now: string[], pressed?: (button: string) => void): string[] {
  const [held, setHeld] = useState(now);
  const before = useRef(now);
  const tell = useRef(pressed);
  tell.current = pressed;
  useEffect(() => {
    const hear = (names: string[]) => {
      const fresh = names.filter((b) => !before.current.includes(b));
      before.current = names;
      setHeld(names);
      fresh.forEach((b) => tell.current?.(b));
    };
    const ask = () => void api.getFrame().then((f) => hear(f.held), () => undefined);
    const heard = addEventListener<[held: string[]]>("remappy_held", hear);
    const timer = setInterval(ask, HERE_MS);
    ask();
    return () => {
      clearInterval(timer);
      removeEventListener("remappy_held", heard);
    };
  }, []);
  return held;
}

/** A button in words, also one that this app gives no job. On the original Legion Go, RB has M1 written on it too. */
export function buttonName(b: string, { id }: State["device"]): string {
  if (b === "rb" && id === "go1") return "RB (M1)";
  if (b === "legion_l" || b === "legion_r") return `Legion ${b.slice(-1).toUpperCase()}`;
  return b === "wheel" ? T.status.wheel : /^[A-Z]\d$/.test(b) ? b : jobName(b);
}

export function Picture({ state, held, ask, done, sign, children }: {
  state: Pick<State, "device" | "can" | "buttons">; held: string[]; ask?: string; done?: string[]; sign?: (button: string) => ReactNode; children?: ReactNode;
}) {
  const { can } = state;
  const shape = shapeOf(state.device);
  const high = shape.high ?? 116;
  const [x, y, w, h] = shape.screen;
  return (
    <div className="rb-go">
      <svg viewBox={`0 0 300 ${high}`}>
        <Shell shape={shape} held={held} ask={ask} />
      </svg>
      <div className="rb-screen" style={{ left: `${x / 3}%`, width: `${w / 3}%`, top: `${(100 * y) / high}%`, height: `${(100 * h) / high}%` }}>
        {children ?? (["left", "right"] as const).map((side) => (
          <div key={side} className={`${side}${(can.back[side]?.length ?? 0) > 3 ? " many" : ""}`}>
            {can.back[side]?.map((b) => (
              <span key={b} className={`rb-spot${held.includes(b) ? " held" : ""}${ask === b ? " ask" : ""}`}>
                <span className={`rb-key${done ? (done.includes(b) ? " set" : "") : state.buttons[b] ? " set" : ""}`}>{b}</span>
                <i>{done?.includes(b) ? <FaCheck size={10} color="#7ee08a" /> : sign?.(b)}</i>
              </span>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}
