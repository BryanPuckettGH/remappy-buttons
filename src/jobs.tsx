// The jobs a back button can have: their names, and a short sign for the picture at the top.
import type { ReactNode } from "react";
import { FaBan, FaCamera, FaEllipsisH, FaSteam } from "react-icons/fa";
import { T } from "./strings";

const B = T.buttons;

/** In words. "Up" alone would not say which stick, so those also say where they belong. */
export function jobName(job: string | undefined): string {
  if (!job) return B.normal;
  if (job === "nothing") return B.nothing;
  for (const [group, jobs] of B.jobs) {
    const name = jobs.find(([id]) => id === job)?.[1];
    if (name) return /^([lr]s_|[lr]3|up|down|left|right)/.test(job) ? `${group}: ${name}` : name;
  }
  return job;
}

const ARROWS: Record<string, string> = { up: "↑", down: "↓", left: "←", right: "→" };
const SIGNS: Record<string, ReactNode> = { nothing: <FaBan />, steam: <FaSteam />, quick: <FaEllipsisH />, picture: <FaCamera /> };

/** As short as it gets, the same in every language. */
export function jobSign(job: string): ReactNode {
  const [stick, way] = job.split("_");
  return SIGNS[job] ?? (way ? `${stick === "ls" ? "L" : "R"}${ARROWS[way]}` : (ARROWS[job] ?? (job === "view" || job === "menu" ? jobName(job) : job.toUpperCase())));
}
