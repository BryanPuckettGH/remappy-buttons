import { useEffect, useRef, useState } from "react";
import type { Side, State } from "./api";
import { jobSign } from "./jobs";
import { buttonName, Picture, useHeld } from "./picture";
import { T } from "./strings";

const SEEN_MS = 2500;      // a press of a button without a job here is explained for so long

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
  const [front, setFront] = useState<string | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  const back = [...(can.back.left ?? []), ...(can.back.right ?? [])];
  const held = useHeld(state.frame.held, (b) => {
    if (back.includes(b)) return setFront(null);
    clearTimeout(timer.current);
    setFront(b);
    timer.current = setTimeout(() => setFront(null), SEEN_MS);
  });
  useEffect(() => () => clearTimeout(timer.current), []);
  const { cells } = state.frame;
  const sides = cells.left || cells.right;
  const shows = state.supported && can.remap;
  const free = Object.keys(state.buttons).length === 0;
  const text = !state.supported ? T.unknown.safe : can.steam ? T.status.deck : !shows ? T.status.none : front ? T.status.front(buttonName(front, state.device)) : can.hears || free ? T.status.hint : "";
  return (
    <div className="rb-hero">
      <Picture state={state} held={held} sign={(b) => state.buttons[b] && jobSign(state.buttons[b])}>
        {shows ? undefined : <b>{device.name ?? T.unknown.nameless}</b>}
      </Picture>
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
