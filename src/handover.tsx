// The buttons used to be a part of Glowy. See py_modules/remappy/takeover.py for how they come here.
import { Focusable } from "@decky/ui";
import { useEffect, useState } from "react";
import { FaHandshake, FaHourglassHalf } from "react-icons/fa";
import { api, vibrates, type Can, type State } from "./api";
import { T } from "./strings";
import { Press, Row, type Act } from "./ui";
import { explain, install } from "./update";

const H = T.handover, P = T.advanced.parts;
const LONG_MS = 60_000;

/** While the buttons are still Glowy's. */
export function Handover({ state, act }: { state: State; act: Act }) {
  const old = state.handover === "old";
  const [note, setNote] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [long, setLong] = useState(false);
  useEffect(() => {
    setLong(false);
    if (old) return;
    const timer = setTimeout(() => setLong(true), LONG_MS);
    return () => clearTimeout(timer);
  }, [old]);
  const update = () =>
    void act(async () => {
      if (busy) return;
      setBusy(true);
      setNote(null);
      const problem = await install("glowy").catch(() => "failed");
      setNote(problem && (problem === "up_to_date" ? H.noUpdate : explain(problem)));
      setBusy(false);
    });
  return (
    <Row>
      <div className="rb-first">
        <b>{old ? <FaHandshake size={14} /> : <FaHourglassHalf size={12} />}{old ? H.oldTitle : H.waitTitle}</b>
        <span>{old ? H.oldText : long ? H.waitLong : H.waitText}</span>
        {old && (
          <Focusable className="rb-buttons">
            <Press on onPress={update}>{busy ? T.sisters.getting : H.update}</Press>
          </Focusable>
        )}
        {note && <span className="rb-warn">{note}</span>}
      </div>
    </Row>
  );
}

/** Once, when they have arrived. */
export function Came({ came, can, refresh }: { came: State["came"]; can: Can; refresh: () => void }) {
  if (!came) return null;
  const what = [came.buttons && H.buttons(came.buttons), came.games && H.games(came.games), ...(came.pad ? [vibrates(can) && P.vibration, can.controls.includes("touchpad") && P.touchpad] : [])].filter(Boolean).join(T.advanced.comma);
  return (
    <Row>
      <div className="rb-first">
        <b><FaHandshake size={14} />{H.cameTitle}</b>
        <span>{H.cameText(what)}</span>
        <Focusable className="rb-buttons">
          <Press onPress={() => void api.readNews().then(refresh, () => undefined)}>{H.ok}</Press>
        </Focusable>
      </div>
    </Row>
  );
}
