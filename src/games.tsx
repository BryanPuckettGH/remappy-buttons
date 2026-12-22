import { ConfirmModal, Focusable, showModal } from "@decky/ui";
import { useState } from "react";
import { FaGamepad } from "react-icons/fa";
import { api, type OwnGame } from "./api";
import { jobName } from "./jobs";
import { T } from "./strings";
import { ACCENT, Styles } from "./styles";
import { Card, Item, Press, Row, type Act } from "./ui";

const G = T.games;

function GamesModal({ games, act, closeModal, close }: { games: OwnGame[]; act: Act; closeModal?: () => void; close: () => void }) {
  const [left, setLeft] = useState(games);
  const [picked, setPicked] = useState<string | null>(null);
  const leave = closeModal ?? close;
  const forget = (id: string) =>
    void act(async () => {
      if (await api.forgetGame(id)) setLeft((old) => old.filter((g) => g.appid !== id));
    });
  return (
    <ConfirmModal bAlertDialog strTitle={G.title} strOKButtonText={T.done} onOK={leave} onCancel={leave} closeModal={() => undefined}>
      <div className="rb rb-scroll">
        <Styles />
        <div className="rb-note" style={{ marginBottom: 10 }}>{left.length ? G.help : G.none}</div>
        {left.map(({ appid, name, buttons }) => (
          <div key={appid} style={{ marginBottom: 8 }}>
            <Card
              on={picked === appid}
              icon={<FaGamepad />}
              title={name || G.nameless}
              text={Object.entries(buttons).map(([b, job]) => `${b} = ${jobName(job)}`).join(T.advanced.comma) || T.buttons.normal}
              pick={() => setPicked(picked === appid ? null : appid)}
            />
            {picked === appid && (
              <Focusable className="rb-buttons"><Press onPress={() => forget(appid)}>{T.scope.like}</Press></Focusable>
            )}
          </div>
        ))}
      </div>
    </ConfirmModal>
  );
}

/** The row that opens the list. Only there if a game has something of its own. */
export function OwnGames({ games, act }: { games: OwnGame[]; act: Act }) {
  if (!games.length) return null;
  const open = () =>
    void act(async () => {
      const modal: { Close: () => void } = showModal(<GamesModal games={games} act={act} close={() => modal.Close()} />, window, { strTitle: G.title });
    });
  return (
    <Row>
      <Item opens icon={<FaGamepad size={14} color={ACCENT} />} title={G.title} text={G.count(games.length)} press={open} />
    </Row>
  );
}
