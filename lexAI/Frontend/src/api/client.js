import axios from 'axios'
import toast from 'react-hot-toast'

const api = axios.create({
  baseURL: '/api',
  timeout: 120000,
})

api.interceptors.response.use(
  res => res,
  err => {
    const msg = err.response?.data?.detail || err.message || 'Request failed'
    toast.error(msg)
    return Promise.reject(err)
  }
)

export const documentsApi = {
  upload: (file, onProgress) => {
    const fd = new FormData()
    fd.append('file', file)
    return api.post('/documents/upload', fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: e => onProgress && onProgress(Math.round((e.loaded / e.total) * 100))
    })
  },
  list:    ()    => api.get('/documents/'),
  get:     (id)  => api.get(`/documents/${id}`),
  chunks:  (id)  => api.get(`/documents/${id}/chunks`),
  delete:  (id)  => api.delete(`/documents/${id}`),
}

export const draftsApi = {
  generate:    (documentId, draftType) => api.post('/drafts/generate', { document_id: documentId, draft_type: draftType }),
  list:        (documentId)            => api.get('/drafts/', { params: documentId ? { document_id: documentId } : {} }),
  get:         (id)                    => api.get(`/drafts/${id}`),
  regenerate:  (id)                    => api.post(`/drafts/${id}/regenerate`),
}

export const editsApi = {
  submit: (draftId, editedContent, editorNotes) =>
    api.post('/edits/submit', { draft_id: draftId, edited_content: editedContent, editor_notes: editorNotes }),
  list: () => api.get('/edits/'),
}

export const analyticsApi = {
  stats:       () => api.get('/analytics/stats'),
  patterns:    () => api.get('/analytics/patterns'),
  improvement: () => api.get('/analytics/improvement'),
}

export default api
