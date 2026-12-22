// Buttons that do nothing: SteamOS has lost the controllers. See py_modules/remappy/reconnect.py.
import { ConfirmModal, Focusable, showModal } from "@decky/ui";
import { useState } from "react";
import { FaPlug } from "react-icons/fa";
import { api, type State } from "./api";
import { T } from "./strings";
import { ACCENT, Styles } from "./styles";
import { Item, Press, Row, Toggle, type Act } from "./ui";

const R = T.reconnect;

function ReconnectModal(props: { auto: boolean | null; set: (on: boolean) => void; close: () => void }) {
  const [now, setNow] = useState<"" | "working" | "back" | "still">("");
  const [auto, setAuto] = useState(props.auto);
  const press = () => {
    if (now === "working") return;
    setNow("working");
    api.connectControllers().then((ok) => setNow(ok ? "back" : "still"), () => setNow("still"));
  };
  return (
    <ConfirmModal bAlertDialog strTitle={R.open} strOKButtonText={T.done} onOK={props.close} onCancel={props.close} closeModal={() => undefined}>
      <div className="rb rb-scroll">
        <Styles />
        <div className="rb-say">{R.text}</div>
        <Focusable className="rb-buttons" style={{ margin: "14px 0 8px" }}>
          <Press on onPress={press}>{now === "working" ? R.working : R.press}</Press>
        </Focusable>
        <div className="rb-big rb-answer">{now && now !== "working" ? R[now] : " "}</div>
        {auto !== null && (
          <Toggle label={R.auto} help={R.autoHelp} on={auto} set={(on) => {
            setAuto(on);
            props.set(on);
          }} />
        )}
      </div>
    </ConfirmModal>
  );
}

export function ReconnectRow({ state, act }: { state: State; act: Act }) {
  const open = () => {
    const modal: { Close: () => void } = showModal(
      <ReconnectModal auto={state.can.detach && !state.kid.locked ? state.auto_reconnect : null} set={(on) => void act(() => api.setReconnect(on))} close={() => modal.Close()} />,
      window, { strTitle: R.open });
  };
  return (
    <Row>
      <Item opens icon={<FaPlug size={14} color={ACCENT} />} title={R.open} text={R.openHelp} press={open} />
    </Row>
  );
}
