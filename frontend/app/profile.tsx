import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { Gift, LoaderCircle, NotebookPen, ShieldX, Trophy, X } from "lucide-react";
import { api, History, Kick, message, Note, number, roleName, timestamp } from "./data";
import { Avatar } from "./identity";
import { ChangeIcon } from "./roster";

type Records = { player: History; notes: Note[]; kicks: Kick[] };

function Editor({ tag, done, cancel, kick }: {
  tag: string; done: () => void; cancel: () => void; kick: boolean;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const text = String(form.get("text")).trim();
    if (!text && !kick) return setError("Enter a note to save.");
    setBusy(true);
    try {
      if (kick) {
        await api("admin/kick-records", { player_tag: tag, reason_category: form.get("reason"), reason_note: text });
      } else {
        await api("admin/notes", { player_tag: tag, note: text });
      }
      done();
    } catch (e) {
      setError(message(e));
      setBusy(false);
    }
  }
  return <form className="editor" onSubmit={save}>
    {kick && <label>Reason<select name="reason">
      {["Inactivity", "Conduct", "Missed requirements", "Other"].map(r => <option key={r}>{r}</option>)}
    </select></label>}
    <label>{kick ? "Details (optional)" : "Note"}
      <textarea name="text" required={!kick} maxLength={1500} rows={3} />
    </label>
    <p>{kick ? "This logs an existing kick. It does not remove a player from the game." : "This note will be visible to the player."}</p>
    {error && <p className="error" role="alert">{error}</p>}
    <div className="actions">
      <button type="button" className="secondary" disabled={busy} onClick={cancel}>Cancel</button>
      <button className="primary" disabled={busy}>{kick ? "Save record" : "Save note"}</button>
    </div>
  </form>;
}

export function Profile({ tag, close }: { tag: string; close?: () => void }) {
  const ref = useRef<HTMLDialogElement>(null);
  const [data, setData] = useState<Records>();
  const [error, setError] = useState("");
  const [editor, setEditor] = useState<"note" | "kick" | null>(null);
  const load = useCallback(async () => {
    const path = "members/" + encodeURIComponent(tag) + "/";
    setError("");
    try {
      const [player, notes, kicks] = await Promise.all([
        api<History>(path + "history"), api<Note[]>(path + "notes"), api<Kick[]>(path + "kick-records"),
      ]);
      setData({ player, notes, kicks });
    } catch (e) {
      setError(message(e));
    }
  }, [tag]);

  useEffect(() => {
    ref.current?.showModal();
    void load();
  }, [load]);

  function renderRecords({ player, notes, kicks }: Records) {
    const entries = [
      ...player.events.map(e => ({
        time: e.event_time, icon: <ChangeIcon type={e.event_type} />,
        title: ({ joined: "Joined", left: "Left", rejoined: "Rejoined" })[e.event_type] + " the clan", body: "",
      })),
      ...notes.map(n => ({
        time: n.created_at, icon: <span className="change-icon note"><NotebookPen size={16} /></span>,
        title: "Note from " + n.created_by, body: n.note,
      })),
      ...kicks.map(k => ({
        time: k.kicked_at, icon: <span className="change-icon left"><ShieldX size={16} /></span>,
        title: "Kick recorded by " + k.kicked_by + " · " + k.reason_category, body: k.reason_note,
      })),
    ].sort((a, b) => b.time.localeCompare(a.time));
    return <>
      <div className="profile-name">
        <Avatar tag={tag} />
        <div><h2 dir="auto">{player.name}</h2><p>{tag} · {roleName(player.role)} · {player.status === "left" ? "Former member" : "Active"}</p></div>
      </div>
      <div className="profile-stats">
        <span><Trophy size={17} /> <b>{number(player.trophies)}</b> trophies</span>
        <span><Gift size={17} /> <b>{number(player.donations)}</b> donations</span>
      </div>
      {close && !editor && <div className="actions">
        <button className="secondary" onClick={() => setEditor("note")}><NotebookPen size={15} />Add note</button>
        <button className="secondary" onClick={() => setEditor("kick")}><ShieldX size={15} />Log kick</button>
      </div>}
      {close && editor && <Editor tag={tag} kick={editor === "kick"} cancel={() => setEditor(null)}
        done={() => {setEditor(null); void load();}} />}
      <h3>Player history</h3>
      <ol className="changes">
        {entries.map((item, i) => <li key={i}>
          <div className="record">{item.icon}<div>
            <b>{item.title}</b><time>{timestamp(item.time)}</time>{item.body && <p>{item.body}</p>}
          </div></div>
        </li>)}
      </ol>
      {!entries.length && <p className="empty">No records yet.</p>}
    </>;
  }
  const content = <>
    {error && <p className="error" role="alert">{error} <button className="link" onClick={load}>Retry</button></p>}
    {data ? renderRecords(data) : !error && <LoaderCircle aria-label="Loading profile" className="spin" />}
  </>;
  return close ? <dialog className="profile panel" aria-label="Player profile" ref={ref} onCancel={close}
    onClick={e => { if (e.target === e.currentTarget) close(); }}>
    <div className="profile-body">
      <button className="close" aria-label="Close profile" onClick={close}><X size={19} /></button>
      {content}
    </div>
  </dialog> : <section className="profile panel profile-body">{content}</section>;
}
