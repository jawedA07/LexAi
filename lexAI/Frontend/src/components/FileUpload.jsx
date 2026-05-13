import { useCallback, useState } from 'react'
import { useDropzone } from 'react-dropzone'
import { Upload, FileText, Loader2, CheckCircle } from 'lucide-react'
import { documentsApi } from '../api/client'
import toast from 'react-hot-toast'

const ACCEPTED = {
  'application/pdf': ['.pdf'],
  'image/png': ['.png'],
  'image/jpeg': ['.jpg', '.jpeg'],
  'text/plain': ['.txt'],
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
}

export default function FileUpload({ onUploaded }) {
  const [uploading, setUploading] = useState(false)
  const [progress, setProgress] = useState(0)
  const [done, setDone] = useState(false)

  const onDrop = useCallback(async (files) => {
    if (!files.length) return
    const file = files[0]
    setUploading(true)
    setProgress(0)
    setDone(false)
    try {
      const res = await documentsApi.upload(file, setProgress)
      setDone(true)
      toast.success(`${file.name} uploaded — processing started`)
      setTimeout(() => { setDone(false); setUploading(false) }, 1500)
      onUploaded && onUploaded(res.data)
    } catch {
      setUploading(false)
    }
  }, [onUploaded])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: ACCEPTED,
    maxFiles: 1,
    disabled: uploading,
  })

  return (
    <div
      {...getRootProps()}
      className={`border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition-all duration-200
        ${isDragActive ? 'border-gold-500 bg-gold-500/10' : 'border-navy-600 hover:border-navy-500 hover:bg-navy-800/50'}
        ${uploading ? 'cursor-not-allowed' : ''}`}
    >
      <input {...getInputProps()} />
      <div className="flex flex-col items-center gap-3">
        {done ? (
          <CheckCircle size={36} className="text-emerald-400" />
        ) : uploading ? (
          <Loader2 size={36} className="text-gold-400 animate-spin" />
        ) : (
          <Upload size={36} className={isDragActive ? 'text-gold-400' : 'text-slate-500'} />
        )}

        {uploading && !done && (
          <div className="w-48 bg-navy-700 rounded-full h-1.5 mt-1">
            <div
              className="bg-gold-500 h-1.5 rounded-full transition-all duration-300"
              style={{ width: `${progress}%` }}
            />
          </div>
        )}

        <div>
          <p className="text-slate-300 font-medium text-sm">
            {done ? 'Upload complete!' : isDragActive ? 'Drop file here' : 'Drag & drop or click to browse'}
          </p>
          <p className="text-slate-500 text-xs mt-1">PDF, PNG, JPG, DOCX, TXT · Max 50 MB</p>
        </div>
      </div>
    </div>
  )
}
