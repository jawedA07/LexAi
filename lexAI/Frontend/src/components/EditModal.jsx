import { useState } from 'react'
import { X, Send, Loader2 } from 'lucide-react'
import { editsApi } from '../api/client'
import toast from 'react-hot-toast'

export default function EditModal({ draft, onClose, onSaved }) {
  const [content, setContent] = useState(draft.current_content || '')
  const [notes, setNotes] = useState('')
  const [saving, setSaving] = useState(false)

  const handleSubmit = async () => {
    if (!content.trim()) return
    setSaving(true)
    try {
      const res = await editsApi.submit(draft.id, content, notes)
      toast.success(`Edit saved! ${res.data.extracted_patterns?.length || 0} patterns learned`)
      onSaved && onSaved(res.data)
      onClose()
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center z-50 p-4">
      <div className="card w-full max-w-4xl max-h-[90vh] flex flex-col shadow-2xl">
        <div className="flex items-center justify-between p-4 border-b border-navy-700">
          <div>
            <h2 className="text-slate-100 font-semibold">Edit Draft</h2>
            <p className="text-xs text-slate-500 mt-0.5">Your edits will be analyzed to improve future drafts</p>
          </div>
          <button onClick={onClose} className="btn-ghost p-1.5"><X size={18} /></button>
        </div>

        <div className="flex-1 overflow-hidden flex flex-col p-4 gap-3">
          <textarea
            value={content}
            onChange={e => setContent(e.target.value)}
            className="flex-1 min-h-[400px] input font-mono text-xs resize-none leading-relaxed"
            placeholder="Edit the draft content here..."
          />
          <div>
            <label className="block text-xs text-slate-500 mb-1">Operator Notes (optional)</label>
            <input
              value={notes}
              onChange={e => setNotes(e.target.value)}
              className="input text-sm"
              placeholder="e.g. 'Always use active voice' or 'Add more specific dates'"
            />
          </div>
        </div>

        <div className="p-4 border-t border-navy-700 flex justify-end gap-2">
          <button onClick={onClose} className="btn-secondary">Cancel</button>
          <button onClick={handleSubmit} disabled={saving} className="btn-primary">
            {saving ? <Loader2 size={15} className="animate-spin" /> : <Send size={15} />}
            Submit Edit & Learn
          </button>
        </div>
      </div>
    </div>
  )
}
