import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft, Edit3, RefreshCw, Loader2, Eye, BookOpen, Sparkles } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import EvidencePanel from '../components/EvidencePanel'
import EditModal from '../components/EditModal'
import { draftsApi } from '../api/client'
import { formatDistanceToNow } from 'date-fns'

const TYPE_LABEL = {
  case_summary:'Case Fact Summary', title_review:'Title Review Summary',
  notice_summary:'Notice Summary', checklist:'Document Checklist', memo:'Internal Memo'
}

export default function DraftEditor() {
  const { id } = useParams()
  const nav = useNavigate()
  const [draft, setDraft] = useState(null)
  const [loading, setLoading] = useState(true)
  const [editing, setEditing] = useState(false)
  const [regenerating, setRegenerate] = useState(false)
  const [tab, setTab] = useState('preview')

  const load = async () => {
    const res = await draftsApi.get(id)
    setDraft(res.data)
    setLoading(false)
  }

  useEffect(() => { load() }, [id])

  const handleRegenerate = async () => {
    setRegenerate(true)
    try {
      const res = await draftsApi.regenerate(id)
      setDraft(res.data)
    } finally {
      setRegenerate(false)
    }
  }

  if (loading) return (
    <div className="flex items-center justify-center h-full">
      <Loader2 size={32} className="text-gold-400 animate-spin" />
    </div>
  )
  if (!draft) return <div className="p-6 text-slate-500">Draft not found</div>

  return (
    <div className="flex flex-col h-full">
      {/* Toolbar */}
      <div className="border-b border-navy-700 bg-navy-900 px-6 py-3 flex items-center justify-between flex-shrink-0">
        <div className="flex items-center gap-3">
          <button onClick={() => nav('/documents')} className="btn-ghost p-1.5">
            <ArrowLeft size={16} />
          </button>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-slate-100 font-semibold text-sm">
                {TYPE_LABEL[draft.draft_type] || draft.draft_type}
              </span>
              {draft.edit_count > 0 && (
                <span className="badge badge-gold text-xs">{draft.edit_count} edit{draft.edit_count !== 1 ? 's' : ''}</span>
              )}
            </div>
            <p className="text-xs text-slate-500">
              Generated {formatDistanceToNow(new Date(draft.created_at), {addSuffix:true})}
              {draft.patterns_applied?.length > 0 && (
                <> · <Sparkles size={10} className="inline text-gold-400" /> {draft.patterns_applied.length} pattern{draft.patterns_applied.length!==1?'s':''} applied</>
              )}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <div className="flex bg-navy-800 rounded-lg p-0.5 text-xs">
            {[['preview', Eye, 'Preview'], ['raw', BookOpen, 'Raw']].map(([v, Icon, l]) => (
              <button key={v} onClick={() => setTab(v)}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md transition-all ${tab===v ? 'bg-navy-700 text-slate-200' : 'text-slate-500 hover:text-slate-300'}`}>
                <Icon size={12} />{l}
              </button>
            ))}
          </div>
          <button onClick={handleRegenerate} disabled={regenerating} className="btn-secondary text-xs py-1.5">
            {regenerating ? <Loader2 size={13} className="animate-spin" /> : <RefreshCw size={13} />} Regenerate
          </button>
          <button onClick={() => setEditing(true)} className="btn-primary text-xs py-1.5">
            <Edit3 size={13} /> Edit & Learn
          </button>
        </div>
      </div>

      {/* Body */}
      <div className="flex-1 flex overflow-hidden">
        {/* Draft content */}
        <div className="flex-1 overflow-y-auto p-6">
          {draft.patterns_applied?.length > 0 && (
            <div className="card p-3 mb-4 border-gold-500/20 bg-gold-500/5">
              <div className="flex items-center gap-2 mb-2">
                <Sparkles size={13} className="text-gold-400" />
                <span className="text-xs font-medium text-gold-400">Patterns applied from past edits</span>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {draft.patterns_applied.slice(0, 3).map((p, i) => (
                  <span key={i} className="text-xs bg-navy-800 text-slate-400 px-2 py-0.5 rounded">{p.slice(0, 60)}…</span>
                ))}
              </div>
            </div>
          )}
          <div className="card p-6">
            {tab === 'preview' ? (
              <div className="prose-legal">
                <ReactMarkdown>{draft.current_content}</ReactMarkdown>
              </div>
            ) : (
              <pre className="text-xs text-slate-300 whitespace-pre-wrap font-mono leading-relaxed">
                {draft.current_content}
              </pre>
            )}
          </div>
        </div>

        {/* Evidence panel */}
        <div className="w-80 flex-shrink-0 border-l border-navy-700 overflow-y-auto p-4 bg-navy-900/50">
          <EvidencePanel evidence={draft.evidence_chunks} />
        </div>
      </div>

      {editing && (
        <EditModal
          draft={draft}
          onClose={() => setEditing(false)}
          onSaved={() => load()}
        />
      )}
    </div>
  )
}
