// Small drawings of the handhelds, matte black with a little light on the edges. They show
// where the sticks are, not every detail. The screen is in the same place on all of them.
import type { ReactNode } from "react";
import type { Device } from "./api";

type Point = [x: number, y: number];
type Shape = {
  /** How high the drawing is, 116 without it. It is always 300 wide. */
  high?: number;
  body: string[]; screen: [x: number, y: number, w: number, h: number]; left: Point; right: Point; round?: number; pad: Point; keys: Point; more?: ReactNode;
  /** Narrow buttons: where, and how far they are turned. */
  small?: Record<string, [x: number, y: number, turn: number]>;
  /** Buttons on the side: from where to where. */
  edge?: Record<string, [x: number, y: number, long: number]>;
  /** Where the buttons are on the back, seen from behind: the right controller is on the left then. */
  behind?: Record<string, [x: number, y: number, w: number, h: number]>;
};

const LINE = "#3b3b42";
const DEEP = "#0a0a0c";
const touchpad = (x: number, y: number, w: number, h: number) => <rect key={`${x}`} x={x} y={y} width={w} height={h} rx="3" fill={DEEP} stroke={LINE} />;

/** The original Legion Go, measured on a photo of it. */
const go: Shape = {
  high: 130,
  body: [
    "M53 5.5 L23.5 10.7 C17 12 13.5 17 13.5 24.5 V98.5 C13.5 106 17 111 23.5 113 L53 124.5 Z",
    "M247 5.5 L276.5 10.7 C283 12 286.5 17 286.5 24.5 V98.5 C286.5 106 283 111 276.5 113 L247 124.5 Z",
    "M56 5 H244 A2 2 0 0 1 246 7 V123 A2 2 0 0 1 244 125 H56 A2 2 0 0 1 54 123 V7 A2 2 0 0 1 56 5 Z",
  ],
  screen: [62, 11, 176, 108], left: [27, 31.5], right: [259, 54.5], round: 9, pad: [39, 54.5], keys: [270.5, 31.5], more: touchpad(248, 69.5, 26, 26.5),
  small: { legion_l: [43, 18, 45], legion_r: [257, 18, -45], menu: [39.5, 81.5, 0], view: [39.5, 94.5, 0] }, edge: { M1: [286, 23, 21], M2: [286, 49, 24] },
  behind: { M3: [18, 50, 17, 23], Y3: [39, 50, 13, 23], Y1: [248, 50, 13, 23], Y2: [248, 76.5, 13, 23] },
};
/** The second one is rounder. */
const go2: Shape = {
  body: [
    "M60 10 H34 C20 10 13 18 13 32 V84 C13 98 20 106 34 106 H60 Z",
    "M240 10 H266 C280 10 287 18 287 32 V84 C287 98 280 106 266 106 H240 Z",
    "M67 8 H233 A5 5 0 0 1 238 13 V103 A5 5 0 0 1 233 108 H67 A5 5 0 0 1 62 103 V13 A5 5 0 0 1 67 8 Z",
  ],
  screen: [68, 14, 164, 88], left: [37, 37], right: [263, 59], pad: [37, 76.5], keys: [263, 27], more: touchpad(253, 81, 20, 18),
};
/** In one piece, rounded at the corners. */
const slab: Shape = {
  body: ["M40 8 H260 C279 8 289 19 289 37 V79 C289 97 279 108 260 108 H40 C21 108 11 97 11 79 V37 C11 19 21 8 40 8 Z"],
  screen: [68, 14, 164, 88], left: [40, 38], right: [260, 66], pad: [40, 76], keys: [260, 30],
};
const goS: Shape = { ...slab, more: touchpad(253, 88, 14, 12) };
/** In one piece, with handles that reach down. */
const grips: Shape = {
  body: ["M38 11 L74 8 H226 L262 11 C278 13 286 23 288 39 L292 82 C293 99 285 109 273 109 C261 109 255 103 246 103 H54 C45 103 39 109 27 109 C15 109 7 99 8 82 L12 39 C14 23 22 13 38 11 Z"],
  screen: [68, 14, 164, 84], left: [40, 38], right: [260, 66], pad: [40, 75], keys: [260, 30],
};
/** The Xbox ones have the handles of a gamepad. */
const xbox: Shape = {
  body: ["M36 17 C48 9 60 8 76 8 H224 C240 8 252 9 264 17 C280 28 289 50 293 78 C296 99 289 112 277 112 C263 112 257 100 243 100 H57 C43 100 37 112 23 112 C11 112 4 99 7 78 C11 50 20 28 36 17 Z"],
  screen: [68, 14, 164, 80], left: [41, 37], right: [259, 64], pad: [41, 73], keys: [259, 30],
};
/** Valve's, with two touchpads. */
const deck: Shape = {
  body: ["M34 9 H266 C284 9 293 21 293 39 V79 C293 97 284 107 267 107 H33 C16 107 7 97 7 79 V39 C7 21 16 9 34 9 Z"],
  screen: [72, 15, 156, 86], left: [53, 33], right: [247, 33], pad: [24, 33], keys: [276, 33],
  more: [touchpad(30, 58, 27, 27), touchpad(243, 58, 27, 27)],
};

export function shapeOf(d: Device): Shape {
  if (d.id === "go1") return go;
  if (d.id === "go2") return go2;
  if (d.id === "gos") return goS;
  if (d.id?.startsWith("xbox")) return xbox;
  if (d.family === "ally" || d.family === "claw") return grips;
  if (d.family === "deck" || d.family === "zotac") return deck;
  return slab;
}

const LIT = "#62dfa0";
const TOP: Record<string, [x: number, y: number]> = { lb: [24, 2], lt: [44, 2], rb: [276, 2], rt: [256, 2] };
const ARROWS: Record<string, [x: number, y: number, w: number, h: number]> = { up: [-3.5, -10.5, 7, 8], down: [-3.5, 2.5, 7, 8], left: [-10.5, -3.5, 8, 7], right: [2.5, -3.5, 8, 7] };
const LETTERS: Record<string, Point> = { y: [0, -8], a: [0, 8], x: [-8, 0], b: [8, 0] };

/** The back of the handheld, after the drawing in Lenovo's user guide. `lit`: found or pressed. `ask`: the one that is asked for.
 * `all`: the ones that this handheld has. */
export function Behind({ shape: s, lit, ask, title, all }: { shape: Shape; lit: string[]; ask: string; title: string; all: string[] }) {
  return (
    <>
      <g fill="#141417" stroke="#4a4a52">{s.body.map((d) => <path key={d} d={d} />)}</g>
      <rect x="66" y="15" width="168" height="34" rx="2" fill={DEEP} stroke={LINE} />
      {[20, 25, 30, 35, 40].map((y) => <path key={y} d={`M72 ${y + 2} H228`} stroke={LINE} strokeWidth="1.5" strokeDasharray="6 2" />)}
      <rect x="68" y="60" width="164" height="64" fill={DEEP} stroke={LINE} />
      <text x="150" y="95" fontSize="9" fontWeight="700" textAnchor="middle" fill="#b9b9c2">{title}</text>
      <rect x="46" y="22" width="7" height="11" rx="2" fill={lit.includes("wheel") ? LIT : LINE} />
      {Object.entries(s.behind ?? {}).filter(([b]) => all.includes(b)).map(([b, [x, y, w, h]]) => (
        <g key={b}>
          {ask === b && <rect x={x - 3} y={y - 3} width={w + 6} height={h + 6} rx="5" fill="none" stroke="#fff" strokeWidth="1.8" className={lit.includes(b) ? undefined : "rb-asked"} />}
          <rect x={x} y={y} width={w} height={h} rx="3" fill={ask === b ? LIT : lit.includes(b) ? "#24513d" : LINE} />
          <text x={x + w / 2} y={y + h / 2 + 2.6} fontSize="7.5" fontWeight="700" textAnchor="middle" fill={ask === b ? "#0a2318" : "#e4e4ea"}>{b}</text>
        </g>
      ))}
    </>
  );
}

/** The handheld from the front. `held`: what is pressed, which lights up. `ask`: the one that is asked for.
 * `sticks`: how far they are moved, see Frame. */
export function Shell({ shape: s, held, ask, sticks = [0, 0, 0, 0] }: { shape: Shape; held: string[]; ask?: string; sticks?: number[] }) {
  const [px, py] = s.pad;
  const [kx, ky] = s.keys;
  const scale = s === deck ? 0.78 : 1;
  const on = (b: string) => held.includes(b);
  const round = s.round ?? 13;
  return (
    <>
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
      <g fill="url(#rb-shell)" stroke="#4a4a52">
        {Object.entries(s.edge ?? {}).map(([b, [x, y, long]]) => (
          <rect key={b} x={x - 1} y={y} width="4" height={long} rx="1.5" className={ask === b ? "rb-asked" : undefined} fill={on(b) || ask === b ? LIT : LINE} />
        ))}
        {s.body.map((d) => <path key={d} d={d} />)}
      </g>
      <rect x={s.screen[0]} y={s.screen[1]} width={s.screen[2]} height={s.screen[3]} rx="2" fill="#000" />
      <g transform={`translate(${px} ${py}) scale(${scale})`}>
        <path d="M-3.5 -10.5 H3.5 V-3.5 H10.5 V3.5 H3.5 V10.5 H-3.5 V3.5 H-10.5 V-3.5 H-3.5 Z" fill={LINE} strokeLinejoin="round" stroke={LINE} />
        {Object.entries(ARROWS).map(([b, [x, y, w, h]]) => on(b) && <rect key={b} x={x} y={y} width={w} height={h} rx="1.5" fill={LIT} />)}
      </g>
      <g transform={`translate(${kx} ${ky}) scale(${scale})`} fontSize="5" fontWeight="700" textAnchor="middle">
        {Object.entries(LETTERS).map(([b, [x, y]]) => (
          <g key={b}>
            <circle cx={x} cy={y} r="3.9" fill={on(b) ? LIT : LINE} />
            <text x={x} y={y + 1.8} fill={on(b) ? "#0a2318" : "#b9b9c2"}>{b.toUpperCase()}</text>
          </g>
        ))}
      </g>
      {Object.entries(s.small ?? {}).map(([b, [x, y, turn]]) => (
        <rect key={b} x={x - 5} y={y - 1.7} width="10" height="3.4" rx="1.5" transform={`rotate(${turn} ${x} ${y})`} fill={on(b) ? LIT : LINE} />
      ))}
      {s.more}
      {([["l3", s.left, sticks[0], sticks[1]], ["r3", s.right, sticks[2], sticks[3]]] as const).map(([b, [x, y], across, down]) => (
        <g key={b}>
          <circle cx={x} cy={y} r={round} fill={DEEP} stroke={on(b) || across || down ? LIT : LINE} strokeWidth="3" />
          <circle className="rb-stick" cx={x} cy={y} r={round * 0.62} fill={on(b) ? LIT : "url(#rb-cap)"} stroke={across || down ? LIT : LINE}
            style={{ transform: `translate(${(across * round) / 8}px, ${(down * round) / 8}px)` }} />
        </g>
      ))}
      {Object.entries(TOP).map(([b, [x, y]]) => on(b) && (
        <g key={b} fontSize="7" fontWeight="700" textAnchor="middle">
          <rect x={x - 8} y={y} width="16" height="9" rx="2.5" fill={LIT} />
          <text x={x} y={y + 7} fill="#0a2318">{b.toUpperCase()}</text>
        </g>
      ))}
    </>
  );
}
