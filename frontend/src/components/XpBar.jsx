export default function XpBar({ level, compact = false }) {
  const pct = Math.round(level.progress * 100)
  return (
    <div className={`xpbar ${compact ? 'xpbar-compact' : ''}`}
         title={`${level.xp} / ${level.next_level_xp} XP`}>
      <span className="xpbar-level">Ур. {level.level}</span>
      <div className="xpbar-track"><div className="xpbar-fill" style={{ width: `${pct}%` }} /></div>
      {!compact && <span className="xpbar-text">{level.xp} / {level.next_level_xp} XP</span>}
    </div>
  )
}
