// Handhelds nobody has tried yet: saying so, and making it easy for their owners to help.
import { ConfirmModal, Focusable, showModal } from "@decky/ui";
import { useEffect, useState } from "react";
import { FaHeart, FaLifeRing, FaQuestionCircle } from "react-icons/fa";
import { api, type State } from "./api";
import { Code } from "./qr";
import { T } from "./strings";
import { ACCENT, Styles } from "./styles";
import { Item, Press, Row } from "./ui";

const H = T.help;
const SEEN = "remappy-buttons:seen:";

function HelpModal({ closeModal, close }: { closeModal?: () => void; close: () => void }) {
  const [got, setGot] = useState<{ path: string | null; url: string | null } | null>(null);
  useEffect(() => {
    let gone = false;
    api.shareReport().then((r) => !gone && setGot(r), () => !gone && setGot({ path: null, url: null }));
    return () => {
      gone = true;
    };
  }, []);
  const leave = () => {
    (closeModal ?? close)();
    void api.closePhone().catch(() => undefined);
  };
  return (
    <ConfirmModal bAlertDialog strTitle={H.title} strOKButtonText={T.done} onOK={leave} onCancel={leave} closeModal={() => undefined}>
      <div className="rb rb-scroll">
        <Styles />
        {!got && <div className="rb-big">{H.working}</div>}
        {got && !got.path && <div className="rb-big">{H.failed}</div>}
        {got?.path && (
          <div className="rb-phone">
            {got.url && <Code text={got.url} />}
            <div>
              <div className="rb-big">{got.url ? H.scan : H.saved}</div>
              {got.url && <ol className="rb-how">{H.steps.map((t) => <li key={t}><span>{t}</span></li>)}</ol>}
              <div className="rb-note" style={{ marginTop: 12 }}>{got.url ? H.file : H.noNetwork}</div>
              <div className="rb-address small">{got.path}</div>
              <div className="rb-note" style={{ marginTop: 10 }}>{H.inside}</div>
            </div>
          </div>
        )}
      </div>
    </ConfirmModal>
  );
}

export function openHelp() {
  const modal: { Close: () => void } = showModal(<HelpModal close={() => modal.Close()} />, window, { strTitle: H.title });
}

export const HelpRow = () => (
  <Row>
    <Item opens icon={<FaLifeRing size={15} color={ACCENT} />} title={H.open} text={H.openHelp} press={openHelp} />
  </Row>
);

/** On a handheld that only a simulated copy of was ever tried, so not on the original Legion Go. Goes away when read. */
export function FirstOne({ state }: { state: State }) {
  const { can, device } = state;
  const key = SEEN + device.id;
  const [seen, setSeen] = useState(() => localStorage.getItem(key) !== null);
  if (device.id === "go1" || device.by_hand || seen || !device.name || !(can.remap || can.controls.length)) return null;
  const done = () => {
    localStorage.setItem(key, "1");
    setSeen(true);
  };
  return (
    <Row>
      <div className="rb-first">
        <b><FaHeart size={12} />{H.first(device.name)}</b>
        <span>{H.firstText}</span>
        <Focusable className="rb-buttons" flow-children="row">
          <Press on onPress={openHelp}>{H.tell}</Press>
          <Press onPress={done}>{H.ok}</Press>
        </Focusable>
      </div>
    </Row>
  );
}

/** On a handheld this app does not know at all, or when nothing of the picked one is there. */
export function Unknown({ picked, pick }: { picked: string | null; pick: () => void }) {
  const U = T.unknown;
  return (
    <Row>
      <div className="rb-first">
        <b><FaQuestionCircle size={13} />{picked ? U.unfit(picked) : U.title}</b>
        <span>{picked ? U.unfitText : U.text}</span>
        <Focusable className="rb-buttons" flow-children="row">
          <Press on onPress={pick}>{U.pick}</Press>
          <Press onPress={openHelp}>{U.press}</Press>
        </Focusable>
      </div>
    </Row>
  );
}
