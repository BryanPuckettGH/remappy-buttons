// What Steam itself knows. None of this is promised by Steam, so each question can go unanswered.

import { api } from "./api";

const LEFT_STICK_CLICK = 25;
type Input = {
  RegisterForControllerInputMessages?: (heard: (controller: number, button: number, down: boolean) => void) => { unregister: () => void } | undefined;
  IdentifyController?: (controller: number) => unknown;
};
const input = () => (window as unknown as { SteamClient?: { Input?: Input } }).SteamClient?.Input;
let controller = 0;      // the one that was used last

/** Tells when the left stick is clicked. Returns what stops it. */
export function onStickClick(clicked: () => void): () => void {
  try {
    const heard = input()?.RegisterForControllerInputMessages?.((from, button, down) => {
      if (typeof from === "number") controller = from;
      if (button === LEFT_STICK_CLICK && down) clicked();
    });
    return () => heard?.unregister();
  } catch {
    return () => undefined;
  }
}

/** Lets the handheld shake, the way a game would. By InputPlumber, or else by Steam. Says which, or null. */
export async function shake(): Promise<"system" | "steam" | null> {
  if (await api.checkShake().catch(() => false)) return "system";
  return shakeBySteam() ? "steam" : null;
}

/** The same as "Test Rumble" in Steam's controller settings. False if Steam has no such thing. */
export function shakeBySteam(): boolean {
  try {
    const shake = input()?.IdentifyController;
    shake?.(controller);
    return !!shake;
  } catch {
    return false;
  }
}
