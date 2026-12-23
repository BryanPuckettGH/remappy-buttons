// Shared with Steamy Power and Glowy Lights. Derived from Legion of Fans, Copyright (c) 2026 marcodifatta, BSD-3-Clause.
// The Quick Access Menu is its own window/document, so a <style> injected into the
// main Steam document never reaches it. Render the stylesheet inside our content
// instead: it then lives in whichever document the panel is shown in.

export const ACCENT = "#62dfa0"; // the mint green of the logo
export const ACCENT_SOFT = "rgba(98, 223, 160, 0.17)";
const TEXT_DIM = "rgba(255, 255, 255, 0.62)";
const CARD_BG = "rgba(255, 255, 255, 0.045)";
const CARD_BORDER = "rgba(255, 255, 255, 0.08)";

const CSS = `
.rb { --accent: ${ACCENT}; --accent-soft: ${ACCENT_SOFT}; color: #fff; }

.rb-chip { display: inline-flex; align-items: center; gap: 6px; font-size: 12px; color: var(--accent); background: var(--accent-soft); padding: 3px 10px; border-radius: 999px; font-weight: 600; }

.rb-metric-label { display: flex; align-items: center; gap: 6px; font-size: 11px; letter-spacing: 0.06em; text-transform: uppercase; color: ${TEXT_DIM}; }

.rb-sec { margin-top: 8px; }
.rb-sec-head { display: flex; align-items: center; justify-content: space-between; padding: 10px 12px; border-radius: 10px; background: ${CARD_BG}; border: 1px solid ${CARD_BORDER}; font-size: 14px; font-weight: 600; }
.rb-sec-head.gpfocus, .rb-sec-head:hover { background: var(--accent-soft); border-color: var(--accent); }
.rb-sec-title { display: flex; align-items: center; gap: 8px; }
.rb-sec-hint { font-size: 12px; color: ${TEXT_DIM}; font-weight: 500; display: flex; align-items: center; gap: 6px; }
.rb-sec-body { padding: 6px 2px 2px; }

.rb-tabs { display: grid; grid-template-columns: repeat(3, 1fr); gap: 4px; padding: 4px; margin: 6px 0; border-radius: 10px; background: ${CARD_BG}; border: 1px solid ${CARD_BORDER}; }
.rb-tab { padding: 8px 2px; border-radius: 7px; text-align: center; font-size: 13px; font-weight: 600; color: ${TEXT_DIM}; }
.rb-tab.on { background: var(--accent); color: #0a2318; }
.rb-tab.gpfocus, .rb-tab:hover { outline: 2px solid #fff; }

.rb-two { grid-template-columns: 1fr 1fr; }
.rb-four { grid-template-columns: repeat(4, 1fr); }
.rb-four .rb-tab { font-size: 12px; }

.rb-credit { margin-top: 10px; padding: 10px; border-radius: 10px; text-align: center; font-size: 13px; font-weight: 600; border-top: 1px solid ${CARD_BORDER}; }
.rb-credit small { display: block; margin-top: 2px; font-size: 11px; font-weight: 400; color: var(--accent); }
.rb-credit.gpfocus, .rb-credit:hover { outline: 2px solid #fff; }

.rb-credit-card { display: flex; align-items: center; justify-content: center; gap: 12px; text-align: left; background: ${CARD_BG}; border: 1px solid ${CARD_BORDER}; }

/* A pop-up must fit the screen of a handheld: long ones scroll inside. */
.rb-scroll { max-height: 62vh; overflow-y: auto; padding: 3px; }
/* While there is more below, the bottom edge fades. Without anything to scroll nothing happens. */
@property --rb-more { syntax: "<length>"; inherits: false; initial-value: 0px; }
@keyframes rb-more { from { --rb-more: 30px; } to { --rb-more: 0px; } }
@supports (animation-timeline: scroll(self)) {
  .rb-scroll { mask-image: linear-gradient(#000 calc(100% - var(--rb-more)), rgba(0,0,0,.12)); animation: rb-more linear both; animation-timeline: scroll(self); animation-range: calc(100% - 30px) 100%; }
}
.rb-picks { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 8px; }
.rb-pick { display: flex; align-items: center; gap: 10px; padding: 10px 12px; border-radius: 10px; background: ${CARD_BG}; border: 1px solid ${CARD_BORDER}; font-size: 14px; font-weight: 600; }
.rb-pick small { display: block; margin-top: 2px; font-size: 12px; font-weight: 400; line-height: 1.35; color: ${TEXT_DIM}; }
.rb-pick-icon { display: inline-flex; color: ${TEXT_DIM}; font-size: 17px; flex: none; }
.rb-pick-text { flex: 1; min-width: 0; }
.rb-pick-check { width: 12px; flex: none; }
.rb-pick.on { background: var(--accent-soft); border-color: var(--accent); }
.rb-pick.on .rb-pick-icon { color: var(--accent); }
.rb-pick.gpfocus, .rb-pick:hover { outline: 2px solid #fff; }

/* Kid Mode. Locked controls only look locked here: the backend refuses the change. */
.rb-kid { display: flex; align-items: center; gap: 12px; margin: 4px 0 10px; padding: 11px 13px; border-radius: 10px; font-size: 15px; font-weight: 700; background: rgba(255,200,87,.14); border: 1px solid rgba(255,200,87,.6); color: #ffd98a; }
.rb-kid small { display: block; margin-top: 1px; font-size: 12px; font-weight: 400; color: rgba(255,255,255,.78); }
.rb-kid.open { background: var(--accent-soft); border-color: var(--accent); color: var(--accent); }
.rb-kid.gpfocus, .rb-kid:hover { outline: 2px solid #fff; }
.rb-locked { opacity: .42; filter: grayscale(1); }
.rb-dots { display: flex; justify-content: center; gap: 10px; margin: 14px 0; }
.rb-dots span { width: 26px; height: 30px; display: flex; align-items: center; justify-content: center; border-bottom: 3px solid rgba(255,255,255,.3); font-size: 22px; font-weight: 700; }
.rb-dots span.on { border-color: var(--accent); background: var(--accent-soft); border-radius: 6px 6px 0 0; }
.rb-pad { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; max-width: 300px; margin: 0 auto 10px; }
.rb-pad .rb-press { padding: 11px 6px; font-size: 18px; display: flex; align-items: center; justify-content: center; }

.rb-about-top { display: flex; align-items: center; gap: 16px; }
.rb-about-name { font-size: 24px; font-weight: 700; line-height: 1.2; margin-bottom: 4px; }
.rb-about-list { display: flex; flex-direction: column; gap: 10px; margin: 18px 0 14px; }
.rb-about-point { display: flex; align-items: flex-start; gap: 12px; font-size: 14px; font-weight: 600; }
.rb-about-point > span { display: inline-flex; padding: 8px; border-radius: 9px; background: var(--accent-soft); color: var(--accent); font-size: 15px; flex: none; }
.rb-about-point small { display: block; margin-top: 1px; font-size: 12px; font-weight: 400; line-height: 1.35; color: ${TEXT_DIM}; }

.rb-group { margin-top: 14px; padding: 4px 2px; font-size: 12px; font-weight: 700; letter-spacing: .05em; text-transform: uppercase; color: var(--accent); border-bottom: 1px solid var(--accent-soft); }

.rb-buttons { display: flex; align-items: center; gap: 8px; margin: 10px 0; }
.rb-press { flex: 1; padding: 9px 6px; border-radius: 8px; text-align: center; font-size: 14px; font-weight: 600; background: rgba(255,255,255,.1); }
.rb-press.on { background: var(--accent); color: #0a2318; }
.rb-press.gpfocus, .rb-press:hover { outline: 2px solid #fff; }

.rb-note { font-size: 12px; color: ${TEXT_DIM}; line-height: 1.4; }

/* Something new, with what to do about it */
.rb-first { margin: 2px 0 8px; padding: 11px 13px 3px; border-radius: 10px; font-size: 12px; line-height: 1.4; background: var(--accent-soft); border: 1px solid var(--accent); }
.rb-first b { display: flex; align-items: center; gap: 7px; margin-bottom: 4px; font-size: 14px; }
.rb-first span { display: block; color: rgba(255,255,255,.78); }
.rb-first span:last-child { margin-bottom: 8px; }
.rb-first .rb-warn { color: #ffb86b; }

/* The drawn handheld at the top */
.rb-hero { position: relative; margin: 4px 0 8px; border-radius: 14px; background: radial-gradient(120% 90% at 50% 0%, #1b3a2c 0%, #0c1712 70%); border: 1px solid ${CARD_BORDER}; overflow: hidden; }
.rb-go { position: relative; }
.rb-go svg { display: block; width: 100%; }
.rb-screen { position: absolute; box-sizing: border-box; padding: 0 9px; display: flex; align-items: center; justify-content: center; text-align: center; }
.rb-screen b { font-size: 14px; line-height: 1.15; }
.rb-screen > div { flex: 1; display: flex; flex-direction: column; gap: 5px; }
.rb-spot { display: flex; align-items: center; gap: 5px; height: 20px; border-radius: 6px; font-size: 12px; font-weight: 700; }
.rb-screen .right .rb-spot { flex-direction: row-reverse; }
.rb-screen .many { gap: 1px; }
.rb-spot i { display: inline-flex; font-style: normal; white-space: nowrap; }
.rb-spot .rb-key { min-width: 26px; padding: 3px 0; font-size: 11px; }
.rb-screen .many .rb-spot { height: 16px; }
.rb-screen .many .rb-key { padding: 1px 0; font-size: 10px; }
.rb-spot.held { color: #fff; }
.rb-spot.ask .rb-key { background: var(--accent); color: #0a2318; animation: rb-ask 1s ease-in-out infinite; }
.rb-asked { animation: rb-asked 1s ease-in-out infinite; }
.rb-stick { transition: transform 60ms linear; }
@keyframes rb-ask { 50% { box-shadow: 0 0 0 2px #fff; } }
@keyframes rb-asked { 50% { opacity: .25; } }
.rb-ask { display: flex; align-items: center; gap: 20px; padding: 8px 14px 8px 8px; border-radius: 12px; background: var(--accent-soft); }
.rb-ask .rb-go { flex: none; width: 46%; }
.rb-ask .grow { flex: 1; min-width: 0; }
.rb-ask .rb-big { font-size: 20px; line-height: 1.25; margin-bottom: 6px; }
.rb-ask .came { color: #7ee08a; font-weight: 700; }
.rb-ask .hint { color: #ffb86b; }
.rb-styles { display: grid; grid-template-columns: repeat(3, 1fr); gap: 5px; margin: 6px 0; }
.rb-styles .rb-press { padding: 8px 2px; font-size: 12px; }
.rb-spot.held .rb-key { background: #fff; color: #0a2318; box-shadow: 0 0 10px 2px var(--accent); }
.rb-under { display: flex; align-items: center; gap: 6px; padding: 0 12px 10px; }
.rb-cell { flex: none; display: inline-flex; align-items: center; gap: 5px; min-width: 50px; font-size: 12px; font-weight: 600; color: ${TEXT_DIM}; }
.rb-cell.right { flex-direction: row-reverse; }
.rb-status { flex: 1; text-align: center; font-size: 12px; line-height: 1.35; color: ${TEXT_DIM}; }
.rb-status.warn { color: #ffb86b; }

.rb-how { margin: 14px 0 0; padding: 0; list-style: none; counter-reset: n; display: grid; gap: 9px; }
.rb-how li { counter-increment: n; display: flex; gap: 10px; font-size: 13px; line-height: 1.4; }
.rb-how li::before { content: counter(n); flex: none; width: 20px; height: 20px; border-radius: 50%; text-align: center; line-height: 20px; font-size: 11px; font-weight: 700; background: var(--accent-soft); color: var(--accent); }

/* Rows that open something */
.rb-item { display: flex; align-items: center; gap: 10px; padding: 9px 12px; margin-bottom: 6px; border-radius: 10px; background: ${CARD_BG}; border: 1px solid ${CARD_BORDER}; font-size: 14px; font-weight: 600; }
.rb-item small { display: block; margin-top: 1px; font-size: 11px; font-weight: 400; color: ${TEXT_DIM}; }
.rb-item > span.grow { flex: 1; min-width: 0; }
.rb-item.on { background: var(--accent-soft); border-color: var(--accent); }
.rb-item.gpfocus, .rb-item:hover { outline: 2px solid #fff; }
.rb-key { min-width: 30px; padding: 5px 0; border-radius: 7px; text-align: center; font-size: 13px; font-weight: 700; background: rgba(255,255,255,.12); }
.rb-key.set { background: linear-gradient(135deg, #7cf0b0, #2cc4a4); color: #0a2318; }

/* The back buttons, left and right as on the handheld */
.rb-title { margin-top: 2px; font-size: 15px; font-weight: 700; }
.rb-sides { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; margin: 4px 0; }
.rb-side { display: flex; flex-direction: column; gap: 6px; min-width: 0; }
.rb-side .rb-metric-label { font-size: 12px; letter-spacing: 0; text-transform: none; white-space: nowrap; }
.rb-tile { display: flex; align-items: center; gap: 8px; min-height: 40px; padding: 5px 8px; box-sizing: border-box; border-radius: 10px; background: ${CARD_BG}; border: 1px solid ${CARD_BORDER}; font-size: 12.5px; font-weight: 600; line-height: 1.2; color: ${TEXT_DIM}; }
.rb-tile > span:last-child { min-width: 0; overflow-wrap: anywhere; }
.rb-tile .rb-key { flex: none; color: #fff; }
.rb-tile .rb-key.set { color: #0a2318; }
.rb-tile.on { background: var(--accent-soft); border-color: var(--accent); color: #fff; }
.rb-tile.rb-twin { background: none; border-style: dashed; opacity: .75; }
.rb-tile.gpfocus, .rb-tile:not(.rb-twin):hover { outline: 2px solid #fff; }
.rb-jobs { display: grid; grid-template-columns: repeat(6, 1fr); gap: 7px; margin: 6px 0 10px; }
.rb-jobs .rb-press { flex: none; }
.rb-phone { display: flex; align-items: flex-start; gap: 22px; margin-top: 6px; }
.rb-qr { flex: none; width: 190px; height: 190px; padding: 12px; box-sizing: border-box; border-radius: 12px; background: #fff; }
.rb-qr svg { display: block; width: 100%; height: 100%; }
.rb-address { margin-top: 4px; font-size: 15px; font-weight: 700; word-break: break-all; color: #fff; }
.rb-address.small { font-size: 12px; font-weight: 600; }
.rb-big { font-size: 17px; font-weight: 700; }
.rb-show { display: flex; align-items: center; justify-content: center; gap: 60px; min-height: 62px; margin: 8px 0; font-size: 34px; color: ${TEXT_DIM}; }
.rb-show .now { color: var(--accent); animation: rb-shake .12s linear infinite; }
@keyframes rb-shake { 0% { transform: translateX(-2px) rotate(-3deg); } 50% { transform: translateX(2px) rotate(3deg); } 100% { transform: translateX(-2px) rotate(-3deg); } }
.rb-result { display: flex; align-items: center; gap: 12px; padding: 9px 12px; margin-bottom: 6px; border-radius: 10px; background: ${CARD_BG}; border: 1px solid ${CARD_BORDER}; font-size: 14px; font-weight: 600; }
.rb-result span { flex: 1; }
.rb-found { display: grid; grid-template-columns: 1fr 1fr; column-gap: 6px; }
.rb-result small { font-size: 13px; font-weight: 400; color: ${TEXT_DIM}; }
.rb-say { font-size: 14px; line-height: 1.45; }
.rb-answer { min-height: 24px; margin-bottom: 8px; font-size: 15px; text-align: center; }
.rb-clip { display: inline-block; max-width: 105px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; vertical-align: bottom; }
`;

export function Styles() {
  return <style>{CSS}</style>;
}
