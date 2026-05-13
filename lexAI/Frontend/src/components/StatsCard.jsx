export default function StatsCard({ label, value, icon: Icon, color = 'gold', sub }) {
  const colors = {
    gold:  'text-gold-400 bg-gold-500/10',
    green: 'text-emerald-400 bg-emerald-500/10',
    blue:  'text-blue-400 bg-blue-500/10',
    purple:'text-purple-400 bg-purple-500/10',
  }
  return (
    <div className="card p-5">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs text-slate-500 font-medium uppercase tracking-wider">{label}</p>
          <p className="text-3xl font-bold text-slate-100 mt-1">{value ?? '—'}</p>
          {sub && <p className="text-xs text-slate-500 mt-1">{sub}</p>}
        </div>
        {Icon && (
          <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${colors[color]}`}>
            <Icon size={20} />
          </div>
        )}
      </div>
    </div>
  )
}
