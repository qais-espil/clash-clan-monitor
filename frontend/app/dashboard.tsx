import { useCallback, useEffect, useRef, useState } from "react";
import { Activity as Pulse, ChevronDown, Inbox, LayoutGrid, LoaderCircle, LogOut, RefreshCw, UsersRound } from "lucide-react";
import { Account, Activity, api, ApiError, Clan, DashboardData, message, Player } from "./data";
import { Brand } from "./identity";
import { Banner, Metrics } from "./overview";
import { Profile } from "./profile";
import { Requests, Roster, Timeline } from "./roster";

const tabs = [
  { id: "overview", label: "Overview", icon: LayoutGrid },
  { id: "members", label: "Members", icon: UsersRound },
  { id: "activity", label: "Activity", icon: Pulse },
  { id: "requests", label: "Requests", icon: Inbox },
];

export function Dashboard({ user, demo, logout }: { user: Account; demo: boolean; logout: () => Promise<void> }) {
  const admin = user.role !== "member";
  const [tab, setTab] = useState("overview");
  const [data, setData] = useState<DashboardData>();
  const [selected, setSelected] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [syncing, setSyncing] = useState(false);
  const [firstSync, setFirstSync] = useState(false);
  const [menu, setMenu] = useState(false);
  const accountRef = useRef<HTMLDivElement>(null);
  const requestId = useRef(0);

  const refresh = useCallback(async () => {
    const id = ++requestId.current;
    try {
      const clan = await api<Clan>("clan/overview");
      const [players, events, requests] = await Promise.all([
        api<Player[]>("members/current"), api<Activity[]>("events/recent?limit=200"), api<Account[]>("admin/users/pending"),
      ]);
      if (id !== requestId.current) return;
      setData({ clan, players, events, requests });
      setFirstSync(false);
      setError("");
    } catch (e) {
      if (id !== requestId.current) return;
      if (e instanceof ApiError && e.status === 404) setFirstSync(true);
      else setError(message(e));
    }
  }, []);

  useEffect(() => {
    function close(e: MouseEvent) {
      if (!accountRef.current?.contains(e.target as Node)) setMenu(false);
    }
    function escape(e: KeyboardEvent) { if (e.key === "Escape") setMenu(false); }
    document.addEventListener("click", close);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("click", close);
      document.removeEventListener("keydown", escape);
    };
  }, []);

  useEffect(() => {
    if (!admin) return;
    function navigate() {
      const current = window.location.hash.slice(1);
      setTab(tabs.some(t => t.id === current) ? current : "overview");
      setSelected("");
      window.scrollTo(0, 0);
      void refresh();
    }
    navigate();
    window.addEventListener("hashchange", navigate);
    const interval = setInterval(() => {
      if (!document.hidden) void refresh();
    }, 60000);
    return () => {
      window.removeEventListener("hashchange", navigate);
      clearInterval(interval);
    };
  }, [admin, refresh]);

  useEffect(() => {
    if (!notice) return;
    const timeout = setTimeout(() => setNotice(""), 4500);
    return () => clearTimeout(timeout);
  }, [notice]);

  async function sync() {
    setSyncing(true);
    setError("");
    setNotice("");
    try {
      const result = await api<{ members_seen: number; joined: number; left: number; rejoined: number }>("sync/clan-members", {});
      setNotice(result.members_seen + " members synced · " + result.joined + " joined · " + result.left + " left · " + result.rejoined + " rejoined");
      await refresh();
    } catch (e) {
      setError(message(e));
    } finally {
      setSyncing(false);
    }
  }

  return <>
    <header>
      <div className="container topbar">
        <a href="#overview" aria-label="Clan Monitor home"><Brand /></a>
        {admin && <nav aria-label="Dashboard">
          {tabs.map(({ id, label, icon: Icon }) => <a key={id} href={"#" + id} aria-current={tab === id ? "page" : undefined}>
            <Icon size={17} />{label}
            {id === "requests" && !!data?.requests.length && <span className="count">{data.requests.length}</span>}
          </a>)}
        </nav>}
        <div className="account" ref={accountRef}>
          {demo && <span className="demo-badge">Demo</span>}
          <button className="account-button" onClick={() => setMenu(!menu)} aria-label="Account menu" aria-expanded={menu}>
            <span className="initial">{user.username[0].toUpperCase()}</span>
            <span className="account-name"><b>{user.username}</b><small>{user.role}</small></span>
            <ChevronDown size={16} />
          </button>
          {menu && <div className="account-menu panel">
            <b>{user.username}</b><small>{user.player_tag}</small>
            <button onClick={() => logout().catch(e => setError(message(e)))}><LogOut size={15} />Sign out</button>
          </div>}
        </div>
      </div>
    </header>
    <main className="container dashboard">
      {notice && <p className="toast" role="status">{notice}</p>}
      {error && <div className="error" role="alert">{error} {admin && <button className="link" onClick={refresh}>Reload</button>}</div>}
      {!admin ? <Profile tag={user.player_tag} /> : firstSync ?
        <section className="panel blank">
          <h1>Sync your first roster</h1>
          <p>Import current players to start tracking membership changes.</p>
          <button className="primary" onClick={sync} disabled={syncing}><RefreshCw size={17} className={syncing ? "spin" : ""} />Sync now</button>
        </section> : data ? <>
          {tab === "overview" && <>
            <Banner clan={data.clan} busy={syncing} onSync={sync} />
            <Metrics data={data} />
            <div className="split">
              <Roster compact players={data.players} openPlayer={setSelected} />
              <Timeline compact events={data.events} openPlayer={setSelected} />
            </div>
          </>}
          {tab === "members" && <Roster players={data.players} openPlayer={setSelected} />}
          {tab === "activity" && <Timeline events={data.events} openPlayer={setSelected} />}
          {tab === "requests" && <Requests requests={data.requests} openPlayer={setSelected}
            reviewed={id => {
              setData({ ...data, requests: data.requests.filter(r => r.id !== id) });
              setNotice("Access request reviewed.");
            }} />}
          <footer>
            <span>{demo ? "Demo clan · Sample data" : data.clan.name + " · " + data.clan.clan_tag}</span>
            <span>{data.clan.sync_interval_minutes ? "Sync every " + data.clan.sync_interval_minutes + " min" : "Manual sync"}</span>
          </footer>
        </> : !error && <div className="blank"><LoaderCircle className="spin" aria-label="Loading clan" /></div>}
      {admin && selected && <Profile tag={selected} close={() => setSelected("")} />}
    </main>
  </>;
}
