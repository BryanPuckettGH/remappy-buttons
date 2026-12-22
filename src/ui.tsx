// Small shared pieces, most of them from Steamy Power. Section is derived from Legion
// of Fans, Copyright (c) 2026 marcodifatta, BSD-3-Clause.
import { Focusable, PanelSectionRow, ToggleField } from "@decky/ui";
import { useState, type CSSProperties, type ReactNode } from "react";
import { FaCheck, FaChevronDown, FaChevronRight } from "react-icons/fa";
import { ACCENT } from "./styles";

/** Runs a change and shows the result. With Kid Mode locked it asks for the PIN instead. */
export type Act = (work: () => Promise<unknown>) => Promise<void>;

export const Row = ({ children }: { children: ReactNode }) => <PanelSectionRow>{children}</PanelSectionRow>;

export function Note({ children, warn }: { children: ReactNode; warn?: boolean }) {
  return (
    <Row>
      <div className="rb-note" style={{ padding: "4px 0", color: warn ? "#ffb86b" : undefined }}>
        {children}
      </div>
    </Row>
  );
}

/** Anything that can be pressed, with a finger or with A. */
export const Tap = ({ className, style, press, first, children }: { className: string; style?: CSSProperties; press: () => void; first?: boolean; children?: ReactNode }) => (
  <Focusable className={className} style={style} onActivate={press} onClick={press} preferredFocus={first}>
    {children}
  </Focusable>
);

export const Press = ({ on, first, onPress, children }: { on?: boolean; first?: boolean; onPress: () => void; children: ReactNode }) => (
  <Tap className={`rb-press${on ? " on" : ""}`} press={onPress} first={first}>
    {children}
  </Tap>
);

/** One of several choices in a pop-up. */
export function Card(props: { on: boolean; icon: ReactNode; title: string; text: string; pick: () => void }) {
  return (
    <Tap className={`rb-pick${props.on ? " on" : ""}`} press={props.pick}>
      <span className="rb-pick-icon">{props.icon}</span>
      <span className="rb-pick-text">
        {props.title}
        <small>{props.text}</small>
      </span>
      <span className="rb-pick-check">{props.on && <FaCheck size={12} />}</span>
    </Tap>
  );
}

/** A row in the panel: a choice, or something that opens. */
export function Item(props: { icon?: ReactNode; title: ReactNode; text?: ReactNode; on?: boolean; opens?: boolean; end?: ReactNode; press: () => void }) {
  return (
    <Tap className={`rb-item${props.on ? " on" : ""}`} press={props.press}>
      {props.icon}
      <span className="grow">
        {props.title}
        {props.text && <small>{props.text}</small>}
      </span>
      {props.end}
      {props.on && <FaCheck size={12} />}
      {props.opens && <FaChevronRight size={11} style={{ opacity: 0.6 }} />}
    </Tap>
  );
}

export function Tabs<Id extends string | null>({ list, now, pick }: { list: [Id, ReactNode][]; now: Id | undefined; pick: (id: Id) => void }) {
  return (
    <Focusable className={`rb-tabs${list.length === 2 ? " rb-two" : list.length === 4 ? " rb-four" : ""}`} flow-children="row">
      {list.map(([id, name]) => (
        <Tap key={String(id)} className={`rb-tab${now === id ? " on" : ""}`} press={() => pick(id)}>
          {name}
        </Tap>
      ))}
    </Focusable>
  );
}

const OPEN_KEY = "remappy-buttons:open";
const openSections: Record<string, boolean> = (() => {
  try {
    return JSON.parse(localStorage.getItem(OPEN_KEY) ?? "{}");
  } catch {
    return {};
  }
})();

/** A titled part of a section. */
export const Group = ({ title, children }: { title: string; children: ReactNode }) => (
  <>
    <Row>
      <div className="rb-group">{title}</div>
    </Row>
    {children}
  </>
);

/** `start`: is it open until somebody closes it? */
export function Section(props: { id: string; icon: ReactNode; title: string; hint?: ReactNode; start?: boolean; children: ReactNode }) {
  const [open, setOpen] = useState(openSections[props.id] ?? !!props.start);
  const toggle = () => {
    openSections[props.id] = !open;
    try {
      localStorage.setItem(OPEN_KEY, JSON.stringify(openSections));
    } catch {
      /* only a convenience */
    }
    setOpen(!open);
  };
  return (
    <>
      <Row>
        <Tap className="rb-sec-head rb-sec" press={toggle}>
          <span className="rb-sec-title">
            <span style={{ color: ACCENT, display: "inline-flex" }}>{props.icon}</span>
            {props.title}
          </span>
          <span className="rb-sec-hint">
            {props.hint}
            {open ? <FaChevronDown size={11} /> : <FaChevronRight size={11} />}
          </span>
        </Tap>
      </Row>
      {open && <div className="rb-sec-body">{props.children}</div>}
    </>
  );
}

export const Toggle = (props: { label: ReactNode; help?: ReactNode; on: boolean; disabled?: boolean; set: (v: boolean) => void }) => (
  <Row>
    <ToggleField label={props.label} description={props.help} checked={props.on} disabled={props.disabled} onChange={props.set} />
  </Row>
);
