import { DropdownItem } from "@decky/ui";
import { useEffect, useState } from "react";
import { FaHandSparkles, FaSave, FaUndo } from "react-icons/fa";
import { api, vibrates, type State } from "./api";
import { openBackups } from "./backup";
import { usePad } from "./buttons";
import { OwnGames } from "./games";
import { HandheldGroup, openWelcome, type Refresh } from "./handheld";
import { HelpRow } from "./help";
import { ReconnectRow } from "./reconnect";
import { T } from "./strings";
import { ACCENT } from "./styles";
import { Group, Item, Note, Row, type Act } from "./ui";

const A = T.advanced;

export function Advanced({ state, act, refresh }: { state: State; act: Act; refresh: Refresh }) {
  const { can, pad } = state;
  const mine = state.handover === "mine";
  const reads = can.controls.includes("auto_off");
  useEffect(() => {
    if (reads) void api.readPad().then(refresh, () => undefined);
  }, [reads]);
  const [sure, setSure] = useState(false);
  const [note, setNote] = useState<string | null>(null);
  const { set: setPad, note: padNote } = usePad(act, state);
  const back = () => {
    if (!sure) return setSure(true);
    setSure(false);
    void act(async () => {
      const ok = await api.putBack();
      setNote(ok ? A.putBackDone : T.backup.failed);
      return ok;
    });
  };
  const { parts } = A;
  const touches = [can.remap && parts.buttons, vibrates(can) && parts.vibration, can.controls.includes("touchpad") && parts.touchpad].filter(Boolean).join(A.comma);
  return (
    <>
      {mine && pad.auto_off !== undefined && (
        <Group title={A.groups.controllers}>
          <Row>
            <DropdownItem
              label={A.autoOff}
              description={A.autoOffHelp}
              layout="below"
              rgOptions={[...(pad.auto_off === "other" ? [["other", T.pad.other]] : []), ...A.autoOffOptions].map(([data, label]) => ({ data, label }))}
              selectedOption={pad.auto_off}
              onChange={(o) => o.data !== "other" && setPad("auto_off", o.data)}
            />
          </Row>
          {padNote}
        </Group>
      )}
      {mine && (can.remap || can.controls.length > 0) && (
        <Group title={A.groups.yours}>
          <OwnGames games={state.games} act={act} />
          <Row>
            <Item opens icon={<FaSave size={14} color={ACCENT} />} title={T.backup.open} text={T.backup.openHelp} press={() => openBackups(state.kid.locked, () => void refresh())} />
            {touches && <Item icon={<FaUndo size={13} color={ACCENT} />} title={sure ? A.putBackSure : A.putBack} text={A.putBackHelp(touches[0].toUpperCase() + touches.slice(1))} press={back} />}
          </Row>
          {note && <Note>{note}</Note>}
        </Group>
      )}
      <HandheldGroup state={state} act={act} refresh={refresh} />
      <Group title={A.groups.help}>
        {state.reconnect && <ReconnectRow state={state} act={act} />}
        <HelpRow />
        <Row>
          <Item opens icon={<FaHandSparkles size={14} color={ACCENT} />} title={T.welcome.again} press={() => void act(async () => openWelcome({ ...state, asked: false }, refresh))} />
        </Row>
      </Group>
    </>
  );
}
