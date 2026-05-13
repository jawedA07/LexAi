import { useEffect, useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { Loader2, RefreshCw } from 'lucide-react'
import FileUpload from '../components/FileUpload'
import DocumentCard from '../components/DocumentCard'
import { documentsApi, draftsApi } from '../api/client'
import toast from 'react-hot-toast'

export default function Documents() {
  const [docs, setDocs] = useState([])
  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(null)
  const nav = useNavigate()

  const load = useCallback(async () => {
    const res = await documentsApi.list()
    setDocs(res.data)
    setLoading(false)
  }, [])

  useEffect(() => {
    load()
    const interval = setInterval(load, 4000)
    return () => clearInterval(interval)
  }, [load])

  const handleGenerate = async (docId, type) => {
    setGenerating(`${docId}-${type}`)
    try {
      const res = await draftsApi.generate(docId, type)
      toast.success('Draft generated!')
      nav(`/drafts/${res.data.id}`)
    } finally {
      setGenerating(null)
    }
  }

  const handleDelete = async (docId) => {
    if (!confirm('Delete this document and all its drafts?')) return
    await documentsApi.delete(docId)
    toast.success('Document deleted')
    load()
  }

  return (
    <div className="p-6 max-w-5xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Documents</h1>
          <p className="text-slate-500 text-sm mt-1">Upload and manage legal documents</p>
        </div>
        <button onClick={load} className="btn-ghost text-xs">
          <RefreshCw size={14} /> Refresh
        </button>
      </div>

      <div className="mb-6">
        <FileUpload onUploaded={() => setTimeout(load, 1000)} />
      </div>

      {loading ? (
        <div className="flex justify-center py-12">
          <Loader2 size={28} className="text-gold-400 animate-spin" />
        </div>
      ) : docs.length === 0 ? (
        <div className="card p-10 text-center">
          <p className="text-slate-500">No documents yet. Upload your first legal document above.</p>
        </div>
      ) : (
        <div className="grid md:grid-cols-2 gap-4">
          {docs.map(doc => (
            <DocumentCard
              key={doc.id}
              doc={doc}
              onGenerate={handleGenerate}
              onDelete={handleDelete}
            />
          ))}
        </div>
      )}
    </div>
  )
}
