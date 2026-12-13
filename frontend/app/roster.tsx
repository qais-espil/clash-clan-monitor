import { useState } from "react";
import { ArrowDown, ArrowRight, ArrowUp, Check, ChevronRight, Crown, LogIn, LogOut, RotateCcw, Search, X } from "lucide-react";
import { Account, Activity, api, Change, message, number, Player, relative, roleName, timestamp } from "./data";
import { Avatar } from "./identity";

type ListProps = { compact?: boolean; openPlayer: (tag: string) => void };

function ViewAll({ tab }: { tab: string }) {
  return <a className="link" href={"#" + tab}>View all <ArrowRight size={15} /></a>;
}

function Filter({ value, change }: { value: string; change: (value: string) => void }) {
  return <div className="field search"><Search size={16} />
    <input value={value} onChange={e => change(e.target.value)} aria-label="Search by name or tag" placeholder="Search by name or tag" />
  </div>;
}

function matches(item: Pick<Player, "name" | "player_tag">, query: string) {
  return [item.name, item.player_tag].some(value => value.toLowerCase().includes(query.trim().toLowerCase()));
}

export function Roster({ players, compact, openPlayer }: { players: Player[] } & ListProps) {
  const [query, setQuery] = useState("");
  const [role, setRole] = useState("");
  const [sort, setSort] = useState<"trophies" | "donations">("trophies");
  const [ascending, setAscending] = useState(false);
  const ranked = [...players].sort((a, b) => (b[sort] ?? -1) - (a[sort] ?? -1)).map((p, index) => ({...p, rank: index + 1}));
  const filtered = ranked.filter(p => matches(p, query) && (!role || roleName(p.role) === role));
  const rows = compact ? ranked.slice(0, 5) : ascending ? filtered.reverse() : filtered;

  function column(key: "trophies" | "donations", title: string) {
    return <th className={key} aria-sort={sort === key ? ascending ? "ascending" : "descending" : "none"}>
      {compact ? title : <button onClick={() => {setSort(key); setAscending(sort === key && !ascending);}}>
        {title} {sort === key && (ascending ? <ArrowUp size={13} /> : <ArrowDown size={13} />)}
      </button>}
    </th>;
  }
  return <section className="panel roster">
    <div className="section-head">
      <h2>{compact ? "Top members" : "Members"}{!compact && <span className="count">{filtered.length}</span>}</h2>
      {compact ? <ViewAll tab="members" /> : <div className="filters">
        <Filter value={query} change={setQuery} />
        <select aria-label="Filter by role" value={role} onChange={e => setRole(e.target.value)}>
          <option value="">All roles</option>
          {[...new Set(players.map(p => roleName(p.role)))].map(value => <option key={value}>{value}</option>)}
        </select>
      </div>}
    </div>
    <div className="table-wrap">
      <table>
        <thead><tr>
          <th className="rank">#</th><th>Player</th><th className="role">Role</th>
          {column("trophies", "Trophies")}{column("donations", "Donations")}<th aria-label="Profile" className="arrow" />
        </tr></thead>
        <tbody>
          {rows.map(p => <tr key={p.player_tag} onClick={() => openPlayer(p.player_tag)}>
            <td className="rank"><span className={"place place-" + p.rank}>{p.rank}</span></td>
            <td>
              <button className="player" aria-label={"View " + p.name} onClick={e => {e.stopPropagation(); openPlayer(p.player_tag);}}>
                <Avatar tag={p.player_tag} />
                <span><b dir="auto">{p.name}</b><small>{p.player_tag}</small></span>
              </button>
            </td>
            <td className="role"><span className={"role-label " + p.role}>
              {p.role === "leader" && <Crown size={13} fill="currentColor" />} {roleName(p.role)}
            </span></td>
            <td className="trophies">{number(p.trophies)}</td>
            <td className="donations">{number(p.donations)}</td>
            <td className="arrow"><ChevronRight size={15} /></td>
          </tr>)}
        </tbody>
      </table>
    </div>
    {!rows.length && <p className="empty">{players.length ? "No players match these filters." : "This clan has no active players."}</p>}
  </section>;
}

export function ChangeIcon({ type }: { type: Change["event_type"] }) {
  const Icon = type === "joined" ? LogIn : type === "left" ? LogOut : RotateCcw;
  return <span className={"change-icon " + type}><Icon size={17} strokeWidth={2.2} /></span>;
}

export function Timeline({ events, compact, openPlayer }: { events: Activity[] } & ListProps) {
  const [type, setType] = useState("");
  const [query, setQuery] = useState("");
  const rows = compact ? events.slice(0, 6) : events.filter(e => matches(e, query) && (!type || e.event_type === type));
  return <section className={"panel timeline" + (compact ? " compact" : "")}>
    <div className="section-head">
      <h2>Recent activity</h2>
      {compact ? <ViewAll tab="activity" /> : <div className="filters">
        <Filter value={query} change={setQuery} />
        <select aria-label="Filter by event" value={type} onChange={e => setType(e.target.value)}>
          <option value="">All events</option><option value="joined">Joined</option>
          <option value="left">Left</option><option value="rejoined">Rejoined</option>
        </select>
      </div>}
    </div>
    <ol className="changes">
      {rows.map((event, i) => <li key={i}>
        <button onClick={() => openPlayer(event.player_tag)}>
          <ChangeIcon type={event.event_type} />
          <span className="story"><b dir="auto">{event.name}</b> {event.event_type} the clan{!compact && <small>{event.player_tag}</small>}</span>
          <time title={timestamp(event.event_time)}>{compact ? relative(event.event_time) : timestamp(event.event_time)}</time>
        </button>
      </li>)}
    </ol>
    {!rows.length && <p className="empty">{events.length ? "No events match these filters." : "No membership changes yet."}</p>}
    {!compact && events.length === 200 && <p className="hint">Showing matches from the latest 200 events.</p>}
  </section>;
}

export function Requests({ requests, reviewed, openPlayer }: {
  requests: Account[]; reviewed: (id: number) => void; openPlayer: (tag: string) => void;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function review(request: Account, action: "approve" | "reject") {
    if (action === "reject" && !window.confirm("Reject the request from " + request.username + "?")) return;
    setBusy(true);
    setError("");
    try {
      await api("admin/users/" + request.id + "/" + action, {});
      reviewed(request.id);
    } catch (e) {
      setError(message(e));
    } finally {
      setBusy(false);
    }
  }
  return <section className="panel requests">
    <div className="section-head"><h2>Access requests <span className="count">{requests.length}</span></h2></div>
    {error && <p className="error" role="alert">{error}</p>}
    {!requests.length && <p className="empty">All caught up. No requests to review.</p>}
    {requests.map(r => <div key={r.id} className="request">
      <button className="player" onClick={() => openPlayer(r.player_tag)}>
        <Avatar tag={r.player_tag} /><span><b>{r.username}</b><small>{r.player_tag}</small></span>
      </button>
      <time>{timestamp(r.created_at)}</time>
      <div>
        <button className="secondary" disabled={busy} onClick={() => review(r, "reject")}><X size={15} /> Reject</button>
        <button className="primary" disabled={busy} onClick={() => review(r, "approve")}><Check size={15} /> Approve</button>
      </div>
    </div>)}
  </section>;
}
