import { useId, useState } from "react";
import { Check, Copy, Gift, RefreshCw, Repeat2, Trophy, UsersRound } from "lucide-react";
import { Clan, DashboardData, number, relative, timestamp } from "./data";
import { Crest } from "./identity";

export function Banner({ clan, busy, onSync }: { clan: Clan; busy: boolean; onSync: () => void }) {
  const [copied, setCopied] = useState(false);
  async function copy() {
    try {
      await navigator.clipboard.writeText(clan.clan_tag);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      window.prompt("Copy clan tag", clan.clan_tag);
    }
  }
  return <section className="banner">
    <Crest />
    <div className="clan-name">
      <h1>{clan.name}</h1>
      <div className="clan-meta">
        <button onClick={copy} aria-label="Copy clan tag" title="Copy clan tag">
          {copied ? <>Copied <Check size={14} /></> : <>{clan.clan_tag} <Copy size={14} /></>}
        </button>
        {clan.last_synced_at && <span title={timestamp(clan.last_synced_at)}>
          <i className="status-dot" />Synced {relative(clan.last_synced_at)}
        </span>}
      </div>
    </div>
    <button className="sync" onClick={onSync} disabled={busy}>
      <RefreshCw size={16} className={busy ? "spin" : ""} /> {busy ? "Syncing…" : "Sync now"}
    </button>
  </section>;
}

function Sparkline({ values }: { values: number[] }) {
  const id = useId();
  if (values.length < 2) return null;
  const min = Math.min(...values);
  const max = Math.max(...values);
  const points = values.map((value, i) => ({
    x: i * 100 / (values.length - 1),
    y: max === min ? 20 : 32 - ((value - min) / (max - min)) * 27,
  }));
  let line = "M0 " + points[0].y;
  for (let i = 1; i < points.length; i++) {
    const a = points[i - 1], b = points[i];
    const mid = (a.x + b.x) / 2;
    line += " C" + [mid, a.y, mid, b.y, b.x, b.y].join(" ");
  }
  return <svg className="spark" viewBox="0 0 102 43" aria-hidden="true">
    <defs>
      <linearGradient id={id} x1="0" x2="0" y1="0" y2="1">
        <stop stopColor="currentColor" stopOpacity=".23" />
        <stop offset="1" stopColor="currentColor" stopOpacity="0" />
      </linearGradient>
    </defs>
    <path d={line + " V43 H0 Z"} fill={"url(#" + id + ")"} />
    <path d={line} fill="none" stroke="currentColor" strokeWidth="2.3" strokeLinecap="round" />
  </svg>;
}

export function Metrics({ data }: { data: DashboardData }) {
  const { clan, players } = data;
  const trophies = players.flatMap(p => p.trophies === null ? [] : [p.trophies]);
  const metrics = [
    { label: "Members", icon: UsersRound, color: "blue", value: players.length,
      series: clan.daily.map(d => d.members), suffix: "/ 50" },
    { label: "Avg. trophies", icon: Trophy, color: "amber",
      value: trophies.length ? Math.round(trophies.reduce((a, b) => a + b) / trophies.length) : null,
      series: clan.daily.map(d => d.trophies) },
    { label: "Donations", icon: Gift, color: "violet", value: players.reduce((n, p) => n + (p.donations ?? 0), 0),
      series: clan.daily.map(d => d.donations) },
    { label: "Rejoins", icon: Repeat2, color: "teal", value: clan.rejoins.reduce((a, b) => a + b),
      series: clan.rejoins, suffix: "in 7 days" },
  ];
  return <section className="metrics" aria-label="Clan statistics">
    {metrics.map(({ label, icon: Icon, color, value, series, suffix }) =>
      <div key={label} className={"panel metric " + color}
        title={label + " · Last 7 days, oldest first · " + (series.map(number).join(" → ") || "No snapshots")}>
        <div className="metric-name"><span><Icon size={18}/></span>{label}</div>
        <div className="metric-data">
          <strong>{number(value)}</strong>{suffix && <small>{suffix}</small>}
          <Sparkline values={series} />
        </div>
      </div>)}
  </section>;
}
