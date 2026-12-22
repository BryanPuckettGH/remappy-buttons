// Small drawings of the handhelds, matte black with a little light on the edges. They show
// where the sticks are, not every detail. The screen is in the same place on all of them.
import type { ReactNode } from "react";
import type { Device } from "./api";

type Point = [x: number, y: number];
type Shape = { body: string[]; screen: [x: number, y: number, w: number, h: number]; left: Point; right: Point; pad: Point; keys: Point; more?: ReactNode };

const LINE = "#3b3b42";
const DEEP = "#0a0a0c";
const touchpad = (x: number, y: number, w: number, h: number) => <rect key={`${x}`} x={x} y={y} width={w} height={h} rx="3" fill={DEEP} stroke={LINE} />;

/** Lenovo's with controllers that come off. */
const go: Shape = {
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
  if (d.id === "go1" || d.id === "go2") return go;
  if (d.id === "gos") return goS;
  if (d.id?.startsWith("xbox")) return xbox;
  if (d.family === "ally" || d.family === "claw") return grips;
  if (d.family === "deck" || d.family === "zotac") return deck;
  return slab;
}

/** Everything but the sticks. */
export function Shell({ shape: s }: { shape: Shape }) {
  const [px, py] = s.pad;
  const [kx, ky] = s.keys;
  const small = s === deck ? 0.78 : 1;
  return (
    <>
      <g fill="url(#rb-shell)" stroke="#4a4a52">
        {s.body.map((d) => <path key={d} d={d} />)}
      </g>
      <rect x={s.screen[0]} y={s.screen[1]} width={s.screen[2]} height={s.screen[3]} rx="2" fill="#000" />
      <g fill={LINE}>
        <g transform={`translate(${px} ${py}) scale(${small})`}>
          <rect x="-3.5" y="-10.5" width="7" height="21" rx="2" />
          <rect x="-10.5" y="-3.5" width="21" height="7" rx="2" />
        </g>
        <g transform={`translate(${kx} ${ky}) scale(${small})`}>
          {[[0, -8], [0, 8], [-8, 0], [8, 0]].map(([x, y]) => <circle key={`${x}${y}`} cx={x} cy={y} r="3.6" />)}
        </g>
      </g>
      {s.more}
    </>
  );
}
