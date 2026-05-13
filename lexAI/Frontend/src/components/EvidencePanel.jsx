import { BookOpen, ChevronDown, ChevronUp } from 'lucide-react'
import { useState } from 'react'

export default function EvidencePanel({ evidence }) {
  const [expanded, setExpanded] = useState(null)
  if (!evidence?.length) return (
    <div className="card p-4 text-center text-slate-500 text-sm">No evidence linked</div>
  )

  return (
    <div className="space-y-2">
      <div className="flex items-center gap-2 mb-3">
        <BookOpen size={15} className="text-gold-400" />
        <span className="text-sm font-semibold text-slate-300">Source Evidence ({evidence.length})</span>
      </div>
      {evidence.map((ev, i) => (
        <div key={i} className="card overflow-hidden">
          <button
            onClick={() => setExpanded(expanded === i ? null : i)}
            className="w-full flex items-center justify-between p-3 text-left hover:bg-navy-800 transition-colors"
          >
            <div className="flex items-center gap-2 min-w-0">
              <span className="badge badge-gold flex-shrink-0">Pg {ev.page_number}</span>
              <span className="text-xs text-slate-400 truncate">{ev.chunk_text.slice(0, 60)}…</span>
            </div>
            <div className="flex items-center gap-2 flex-shrink-0">
              <div className="flex items-center gap-1">
                <div className="w-16 h-1 bg-navy-700 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-gold-500 rounded-full"
                    style={{ width: `${Math.min(100, ev.relevance_score * 100)}%` }}
                  />
                </div>
                <span className="text-xs text-slate-500">{(ev.relevance_score * 100).toFixed(0)}%</span>
              </div>
              {expanded === i ? <ChevronUp size={14} className="text-slate-500" /> : <ChevronDown size={14} className="text-slate-500" />}
            </div>
          </button>
          {expanded === i && (
            <div className="px-3 pb-3 border-t border-navy-700">
              <p className="text-xs text-slate-400 leading-relaxed mt-2 font-mono">{ev.chunk_text}</p>
            </div>
          )}
        </div>
      ))}
    </div>
  )
}
