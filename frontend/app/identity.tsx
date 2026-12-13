import { Bird, Bolt, Crown, Flame, Gem, Mountain, Orbit, Sparkles, Sword, Trees, Zap } from "lucide-react";

export function Brand() {
  return <span className="brand">
    <svg aria-hidden="true" viewBox="0 0 42 46" width="32" height="36">
      <path fill="#345ef4" d="M21 0 41 7v14Q40 36 21 46 2 36 1 21V7z" />
      <path fill="#1e40c9" d="M21 0v46q19-10 20-25V7z" />
      <path fill="#fff" d="m9 13 7 5 5-9 5 9 7-5-3 13H12zm4 16h16l-8 7z" />
    </svg>
    Clan Monitor
  </span>;
}

export function Crest() {
  return <svg className="crest" viewBox="0 0 112 130" aria-hidden="true">
    <defs>
      <linearGradient id="gold" x2="0.35" y2="1">
        <stop stopColor="#fffbb5" /><stop offset=".25" stopColor="#ffba38" />
        <stop offset=".5" stopColor="#fff7a4" /><stop offset=".68" stopColor="#ffab23" />
        <stop offset="1" stopColor="#fcd765" />
      </linearGradient>
      <linearGradient id="sky" x2="0" y2="1">
        <stop stopColor="#399cff" /><stop offset=".55" stopColor="#1955d4" /><stop offset="1" stopColor="#09236f" />
      </linearGradient>
    </defs>
    <path d="M56 3Q84 16 108 16V60Q108 99 56 127 4 99 4 60V16Q28 16 56 3" fill="#9f531a" stroke="#151938" strokeWidth="5"/>
    <path d="M56 1Q84 14 108 14V57Q108 96 56 124 4 96 4 57V14Q28 14 56 1" fill="url(#gold)" />
    <path d="M56 11Q78 21 99 22V57Q99 91 56 113 13 91 13 57V22Q34 21 56 11Z" fill="url(#sky)" stroke="#ae641f" strokeWidth="3" />
    <path d="M56 12Q78 22 98 23V57Q98 90 56 111Z" fill="#041665" opacity=".32" />
    <path d="m56 18 2.8 9L68 30l-9.2 2.5L56 42l-3-9.5L44 30l9-3Z" fill="url(#gold)" />
    <path d="m34 38 1.5 4 4.5 1-4.5 1.5L34 49l-1.5-4.5L28 43l4.5-1Zm44 0 1.5 4 4.5 1-4.5 1.5L78 49l-1.5-4.5L72 43l4.5-1Z" fill="#b5ecff" />
    <path d="m17 70 17-17 8 8 14-16 15 16 8-8 16 17-4 9-12-10-7 7-16-16-16 16-7-7-12 10Z" fill="white" />
    <path d="m56 45 15 16 8-8 16 17-4 9-12-10-7 7-16-16Z" fill="#aed4ff" />
    <path d="M30 85 56 68l26 17-26 17Z" fill="#fff"/>
    <path d="M56 68 82 85l-26 17Z" fill="#aed4ff"/>
    <path d="m56 79 9 6-9 6-9-6Z" fill="#1757ca"/>
  </svg>;
}

const symbols = [Crown, Flame, Zap, Mountain, Gem, Sword, Trees, Bird, Orbit, Sparkles, Bolt];
const colors = ["blue", "violet", "teal", "coral", "indigo", "amber"];

export function Avatar({ tag }: { tag: string }) {
  const hash = Array.from(tag).reduce((n, c) => (n * 31 + c.charCodeAt(0)) >>> 0, 0);
  const Icon = symbols[Math.floor(hash / 41) % symbols.length];
  return <span className={"avatar " + colors[Math.floor(hash / 118) % colors.length]} aria-hidden="true">
    <Icon size={19} strokeWidth={2.25} />
  </span>;
}
