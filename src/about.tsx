import { ConfirmModal, Navigation, showModal } from "@decky/ui";
import type { ReactNode } from "react";
import { FaGamepad, FaGithub, FaPlug, FaWaveSquare } from "react-icons/fa";
import { vibrates, type Other, type State } from "./api";
import { CoffeeCard } from "./coffee";
import { GlowyLogo, RemappyLogo, SteamyLogo } from "./logo";
import { T } from "./strings";
import { Styles } from "./styles";
import { Tap } from "./ui";
import { useSister } from "./update";

const A = T.about;
const ICONS: Record<string, ReactNode> = { remap: <FaGamepad />, controls: <FaWaveSquare />, lost: <FaPlug /> };
const LOGOS = { steamy: <SteamyLogo size={38} />, glowy: <GlowyLogo size={38} /> };

/** Closes whatever is open and shows the page in Steam's browser. */
export function openWeb(address: string) {
  Navigation.CloseSideMenus?.();
  Navigation.NavigateToExternalWeb(`https://${address}`);
}

function SisterCard({ who, state, before }: { who: Other; state: State; before?: () => void }) {
  const { press, label, note } = useSister(who, state.sisters[who], before);
  return (
    <>
      <Tap className="rb-item" press={press}>
        {LOGOS[who]}
        <span className="grow">
          {T.sisters[who].name}
          <small>{T.sisters[who].what}</small>
        </span>
        <span className="rb-chip">{label}</span>
      </Tap>
      {note && <div className="rb-note" style={{ paddingBottom: 6 }}>{note}</div>}
    </>
  );
}

/** Our two other apps: get them, or open them. */
export const Sisters = ({ state, before }: { state: State; before?: () => void }) => (
  <>
    <SisterCard who="steamy" state={state} before={before} />
    <SisterCard who="glowy" state={state} before={before} />
  </>
);

function AboutModal({ state, closeModal, close }: { state: State; closeModal?: () => void; close: () => void }) {
  const { can, device, version } = state;
  const points = [...(can.steam ? [] : ["remap"]), ...(can.controls.length ? ["controls"] : []), ...(can.detach ? ["lost"] : [])];
  const leave = closeModal ?? close;
  const visit = () => {
    leave();
    openWeb(T.credit.link);
  };
  return (
    <ConfirmModal bAlertDialog strTitle="" strOKButtonText={T.close} onOK={leave} onCancel={leave} closeModal={() => undefined}>
      <div className="rb rb-scroll">
        <Styles />
        <div className="rb-about-top">
          <RemappyLogo size={84} />
          <div>
            <div className="rb-about-name">{T.name}</div>
            <span className="rb-chip">{A.version(version)}{state.supported && device.name ? ` · ${device.name}` : ""}</span>
            <div className="rb-note" style={{ marginTop: 6 }}>{A.what}</div>
          </div>
        </div>
        <div className="rb-about-list">
          {points.map((id) => (
            <div key={id} className="rb-about-point">
              <span>{ICONS[id]}</span>
              <div>
                {id === "controls" ? T.pad.title(vibrates(can), can.controls.includes("touchpad")) : A.points[id][0]}
                <small>{id === "controls" ? T.handheld.controls : A.points[id][1]}</small>
              </div>
            </div>
          ))}
        </div>
        <div className="rb-metric-label" style={{ marginBottom: 6 }}>{A.sister}</div>
        <Sisters state={state} before={leave} />
        <div className="rb-note" style={{ margin: "10px 0" }}>
          <div>{A.contact} <b style={{ color: "#fff" }}>{T.credit.mail}</b></div>
          <div style={{ marginTop: 8 }}>{A.count}</div>
        </div>
        <CoffeeCard wide before={leave} />
        <Tap className="rb-credit rb-credit-card" press={visit}>
          <FaGithub size={22} />
          <div>
            {T.credit.by}
            <small>{T.credit.link}</small>
          </div>
        </Tap>
        <div className="rb-note" style={{ textAlign: "center", marginTop: 10 }}>{A.thanks} {A.translated}</div>
      </div>
    </ConfirmModal>
  );
}

export function openAbout(state: State) {
  const modal: { Close: () => void } = showModal(<AboutModal state={state} close={() => modal.Close()} />, window, { strTitle: A.title });
}
