import { FileText, Clock, CheckCircle, AlertCircle, Loader2, Trash2, Zap } from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'

const STATUS = {
  uploading:  { icon: Loader2,      cls: 'badge-gray',  label: 'Uploading',   spin: true  },
  processing: { icon: Loader2,      cls: 'badge-blue',  label: 'Processing',  spin: true  },
  ready:      { icon: CheckCircle,  cls: 'badge-green', label: 'Ready',       spin: false },
  error:      { icon: AlertCircle,  cls: 'badge-red',   label: 'Error',       spin: false },
}

const TYPE_LABELS = {
  case_summary:   'Case Summary',
  title_review:   'Title Review',
  notice_summary: 'Notice Summary',
  checklist:      'Checklist',
  memo:           'Internal Memo',
}

export default function DocumentCard({ doc, onGenerate, onDelete }) {
  const s = STATUS[doc.status] || STATUS.error
  const Icon = s.icon

  return (
    <div className="card p-4 hover:border-navy-600 transition-all duration-200">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-start gap-3 min-w-0">
          <div className="w-9 h-9 bg-navy-800 rounded-lg flex items-center justify-center flex-shrink-0 mt-0.5">
            <FileText size={18} className="text-gold-400" />
          </div>
          <div className="min-w-0">
            <p className="text-slate-200 font-medium text-sm truncate" title={doc.original_filename}>
              {doc.original_filename}
            </p>
            <div className="flex flex-wrap items-center gap-2 mt-1.5">
              <span className={s.cls}>
                <Icon size={10} className={s.spin ? 'animate-spin mr-1' : 'mr-1'} />
                {s.label}
              </span>
              <span className="badge badge-gray">{doc.file_type.toUpperCase()}</span>
              {doc.ocr_used && <span className="badge badge-blue">OCR</span>}
              {doc.page_count > 1 && (
                <span className="text-xs text-slate-500">{doc.page_count}p</span>
              )}
              {doc.chunk_count > 0 && (
                <span className="text-xs text-slate-500">{doc.chunk_count} chunks</span>
              )}
            </div>
          </div>
        </div>
        <button onClick={() => onDelete(doc.id)} className="btn-ghost p-1.5 text-slate-600 hover:text-red-400 flex-shrink-0">
          <Trash2 size={14} />
        </button>
      </div>

      {doc.status === 'ready' && (
        <div className="mt-3 pt-3 border-t border-navy-700">
          <p className="text-xs text-slate-500 mb-2">Generate draft:</p>
          <div className="flex flex-wrap gap-1.5">
            {Object.entries(TYPE_LABELS).map(([value, label]) => (
              <button
                key={value}
                onClick={() => onGenerate(doc.id, value)}
                className="text-xs bg-navy-800 hover:bg-navy-700 hover:text-gold-400
                           text-slate-400 px-2.5 py-1 rounded-md transition-all duration-150 flex items-center gap-1"
              >
                <Zap size={10} />
                {label}
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="mt-2 flex items-center gap-1 text-xs text-slate-600">
        <Clock size={10} />
        {formatDistanceToNow(new Date(doc.created_at), { addSuffix: true })}
      </div>
    </div>
  )
}
