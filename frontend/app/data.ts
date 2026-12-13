export type Account = {
  id: number;
  username: string;
  role: "owner" | "admin" | "member";
  player_tag: string;
  created_at: string;
};
export type Player = {
  name: string;
  player_tag: string;
  status: "active" | "left";
  role: string | null;
  donations: number | null;
  trophies: number | null;
  first_seen_at: string;
  last_seen_at: string;
};
export type Change = {
  event_time: string;
  event_type: "joined" | "left" | "rejoined";
};
export type Activity = Change & Pick<Player, "name" | "player_tag">;
export type History = Player & { events: Change[] };
export type Note = { id: number; note: string; created_by: string; created_at: string };
export type Kick = { id: number; reason_category: string; reason_note: string | null; kicked_by: string; kicked_at: string };
export type Clan = {
  name: string;
  clan_tag: string;
  last_synced_at: string | null;
  sync_interval_minutes: number;
  daily: { date: string; members: number; trophies: number; donations: number }[];
  rejoins: number[];
};
export type DashboardData = {
  clan: Clan;
  players: Player[];
  events: Activity[];
  requests: Account[];
};

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

export async function api<T>(path: string, body?: object): Promise<T> {
  const response = await fetch("/api/" + path, body === undefined ? { cache: "no-store" } : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  }).catch(() => { throw new ApiError(0, "Connection lost. Check your network and try again."); });
  const result = await response.json();
  if (!response.ok) {
    if (response.status === 401 && !path.startsWith("auth/")) {
      window.dispatchEvent(new Event("session-expired"));
    }
    const detail = result.detail;
    throw new ApiError(response.status, typeof detail === "string" ? detail :
      detail?.[0]?.msg ?? "The request failed. Try again.");
  }
  return result;
}

export const message = (error: unknown) => error instanceof Error ? error.message : "Something went wrong.";
export const number = (value: number | null) => value === null ? "—" : value.toLocaleString("en-US");
export const roleName = (role: string | null) => {
  if (!role) return "Unknown";
  if (role === "coLeader") return "Co-leader";
  if (role === "admin") return "Elder";
  return role[0].toUpperCase() + role.slice(1);
};

// The initial PostgreSQL schema stores UTC timestamps without offsets.
export function date(value: string) {
  return new Date(/(Z|[+-]\d\d:\d\d)$/.test(value) ? value : value + "Z");
}
export function timestamp(value: string) {
  return date(value).toLocaleString("en-US", { month: "short", day: "numeric", year: "numeric", hour: "numeric", minute: "2-digit" });
}
export function relative(value: string) {
  const min = Math.max(0, Math.floor((Date.now() - date(value).getTime()) / 60000));
  if (min < 1) return "just now";
  if (min < 60) return min + "m ago";
  if (min < 1440) return Math.floor(min / 60) + "h ago";
  return Math.floor(min / 1440) + "d ago";
}
