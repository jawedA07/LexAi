import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { FileText, Layers, Edit3, Brain, ArrowRight, Loader2, Plus } from 'lucide-react'
import StatsCard from '../components/StatsCard'
import { analyticsApi, documentsApi, draftsApi } from '../api/client'
import { formatDistanceToNow } from 'date-fns'

export default function Dashboard() {
  const [stats, setStats]   = useState(null)
  const [docs, setDocs]     = useState([])
  const [drafts, setDrafts] = useState([])
  const [loading, setLoading] = useState(true)
  const nav = useNavigate()

  useEffect(() => {
    Promise.all([
      analyticsApi.stats(),
      documentsApi.list(),
      draftsApi.list(),
    ]).then(([s, d, dr]) => {
      setStats(s.data)
      setDocs(d.data.slice(0, 4))
      setDrafts(dr.data.slice(0, 4))
    }).finally(() => setLoading(false))
  }, [])

  if (loading) return (
    <div className="flex items-center justify-center h-full">
      <Loader2 size={32} className="text-gold-400 animate-spin" />
    </div>
  )

  const TYPE_LABEL = {
    case_summary:'Case Summary', title_review:'Title Review',
    notice_summary:'Notice Summary', checklist:'Checklist', memo:'Memo'
  }

  return (
    <div className="p-6 max-w-6xl mx-auto">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-slate-100">Dashboard</h1>
        <p className="text-slate-500 text-sm mt-1">Legal Document Intelligence — Pearson Specter Litt</p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <StatsCard label="Documents"    value={stats?.total_documents} icon={FileText} color="gold"   />
        <StatsCard label="Drafts"       value={stats?.total_drafts}    icon={Layers}   color="blue"   />
        <StatsCard label="Edits"        value={stats?.total_edits}     icon={Edit3}    color="green"  />
        <StatsCard label="Patterns"     value={stats?.total_patterns}  icon={Brain}    color="purple"
          sub={stats?.avg_similarity_score ? `Avg similarity: ${(stats.avg_similarity_score * 100).toFixed(0)}%` : undefined}
        />
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        {/* Recent Documents */}
        <div className="card p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-slate-200 text-sm">Recent Documents</h2>
            <button onClick={() => nav('/documents')} className="btn-ghost text-xs py-1">
              View all <ArrowRight size={12} />
            </button>
          </div>
          {docs.length === 0 ? (
            <div className="text-center py-8">
              <p className="text-slate-500 text-sm">No documents yet</p>
              <button onClick={() => nav('/documents')} className="btn-primary mt-3 mx-auto text-xs py-1.5">
                <Plus size={13} /> Upload Document
              </button>
            </div>
          ) : (
            <div className="space-y-2">
              {docs.map(d => (
                <div key={d.id} className="flex items-center gap-3 p-2 rounded-lg hover:bg-navy-800 transition-colors">
                  <div className="w-8 h-8 bg-navy-800 rounded-md flex items-center justify-center flex-shrink-0">
                    <FileText size={14} className="text-gold-400" />
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="text-sm text-slate-300 truncate">{d.original_filename}</p>
                    <p className="text-xs text-slate-600">{formatDistanceToNow(new Date(d.created_at), {addSuffix:true})}</p>
                  </div>
                  <span className={`badge ${d.status==='ready'?'badge-green':d.status==='error'?'badge-red':'badge-blue'}`}>
                    {d.status}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Recent Drafts */}
        <div className="card p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-slate-200 text-sm">Recent Drafts</h2>
          </div>
          {drafts.length === 0 ? (
            <div className="text-center py-8 text-slate-500 text-sm">No drafts generated yet</div>
          ) : (
            <div className="space-y-2">
              {drafts.map(d => (
                <div
                  key={d.id}
                  onClick={() => nav(`/drafts/${d.id}`)}
                  className="flex items-center gap-3 p-2 rounded-lg hover:bg-navy-800 transition-colors cursor-pointer group"
                >
                  <div className="w-8 h-8 bg-gold-500/10 rounded-md flex items-center justify-center flex-shrink-0">
                    <Layers size={14} className="text-gold-400" />
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="text-sm text-slate-300">{TYPE_LABEL[d.draft_type] || d.draft_type}</p>
                    <p className="text-xs text-slate-600">{formatDistanceToNow(new Date(d.created_at), {addSuffix:true})} · {d.edit_count} edit{d.edit_count !== 1 ? 's' : ''}</p>
                  </div>
                  <ArrowRight size={14} className="text-slate-600 group-hover:text-gold-400 transition-colors" />
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
