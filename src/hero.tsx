import { addEventListener, removeEventListener } from "@decky/api";
import { useEffect, useState } from "react";
import { api, type Side, type State } from "./api";
import { jobSign } from "./jobs";
import { Shell, shapeOf } from "./shapes";
import { T } from "./strings";

const HERE_MS = 2500;      // so long as it hears from us, the app listens for the back buttons

const Stick = ({ at: [x, y] }: { at: [number, number] }) => (
  <g>
    <circle cx={x} cy={y} r="13" fill="#0a0a0c" stroke="#3b3b42" strokeWidth="3" />
    <circle cx={x} cy={y} r="8" fill="url(#rb-cap)" stroke="#3b3b42" />
  </g>
);

/** How full a controller is, with its battery drawn next to it. */
function Cell({ side, cell }: { side: Side; cell: { pct: number; loose: boolean } | undefined }) {
  if (!cell) return <span className="rb-cell" />;
  const color = !cell.loose ? "#7ee08a" : cell.pct <= 15 ? "#ff6b6b" : undefined;
  return (
    <span className={`rb-cell ${side}`} style={{ color }} aria-label={T.controller.level(side, cell.pct, !cell.loose)}>
      <svg width="20" height="10" viewBox="0 0 20 10">
        <rect x=".6" y=".6" width="16.4" height="8.8" rx="2.4" fill="none" stroke="currentColor" strokeOpacity=".75" strokeWidth="1.2" />
        <rect x="18" y="3" width="1.6" height="4" rx=".8" fill="currentColor" opacity=".75" />
        <rect x="2.2" y="2.2" width={(13.2 * Math.max(8, cell.pct)) / 100} height="5.6" rx="1.2" fill="currentColor" />
        {!cell.loose && <path d="M10 .2 L6 5.6 H8.6 L7.6 9.8 L12 4.2 H9.2 Z" fill="#fff" stroke="#0c1712" strokeWidth=".8" />}
      </svg>
      {cell.pct}%
    </span>
  );
}

/** The handheld at the top. Its screen shows every back button and what it does, and one that is
 * pressed lights up. */
export function Hero({ state }: { state: State }) {
  const { can, device } = state;
  const shape = shapeOf(device);
  const [held, setHeld] = useState(state.frame.held);
  useEffect(() => {
    const heard = addEventListener<[held: string[]]>("remappy_held", setHeld);
    const timer = setInterval(() => void api.getFrame().then((f) => setHeld(f.held), () => undefined), HERE_MS);
    return () => {
      clearInterval(timer);
      removeEventListener("remappy_held", heard);
    };
  }, []);
  const [x, y, w, h] = shape.screen;
  const { cells } = state.frame;
  const sides = cells.left || cells.right;
  const shows = state.supported && can.remap;
  const free = Object.keys(state.buttons).length === 0;
  const text = !state.supported ? T.unknown.safe : can.steam ? T.status.deck : !shows ? T.status.none : can.hears || free ? T.status.hint : "";
  return (
    <div className="rb-hero">
      <div className="rb-go">
        <svg viewBox="0 0 300 116">
          <defs>
            <linearGradient id="rb-shell" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor="#1d1d20" />
              <stop offset="1" stopColor="#0c0c0e" />
            </linearGradient>
            <radialGradient id="rb-cap">
              <stop offset="0" stopColor="#101012" />
              <stop offset="1" stopColor="#232327" />
            </radialGradient>
          </defs>
          <Shell shape={shape} />
          <Stick at={shape.left} />
          <Stick at={shape.right} />
        </svg>
        <div className="rb-screen" style={{ left: `${x / 3}%`, width: `${w / 3}%`, top: `${y / 1.16}%`, height: `${h / 1.16}%` }}>
          {shows ? (["left", "right"] as const).map((side) => (
            <div key={side} className={`${side}${(can.back[side]?.length ?? 0) > 3 ? " many" : ""}`}>
              {can.back[side]?.map((b) => (
                <span key={b} className={`rb-spot${held.includes(b) ? " held" : ""}`}>
                  <span className={`rb-key${state.buttons[b] ? " set" : ""}`}>{b}</span>
                  <i>{state.buttons[b] ? jobSign(state.buttons[b]) : ""}</i>
                </span>
              ))}
            </div>
          )) : <b>{device.name ?? T.unknown.nameless}</b>}
        </div>
      </div>
      {(text || sides) && (
        <div className="rb-under">
          {sides && <Cell side="left" cell={cells.left} />}
          <div className="rb-status">{text}</div>
          {sides && <Cell side="right" cell={cells.right} />}
        </div>
      )}
    </div>
  );
}
