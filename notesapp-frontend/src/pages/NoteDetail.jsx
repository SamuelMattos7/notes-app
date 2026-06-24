import { useState, useEffect } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import Layout from '../components/Layout'
import { notesApi } from '../api/client'

const IconEdit = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" style={{ width: 15, height: 15 }}>
    <path d="M11 4H4a2 2 0 00-2 2v14a2 2 0 002 2h14a2 2 0 002-2v-7"/>
    <path d="M18.5 2.5a2.121 2.121 0 013 3L12 15l-4 1 1-4 9.5-9.5z"/>
  </svg>
)

const IconTrash = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" style={{ width: 15, height: 15 }}>
    <polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14H6L5 6"/>
    <path d="M10 11v6M14 11v6M9 6V4h6v2"/>
  </svg>
)

const IconBack = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" style={{ width: 15, height: 15 }}>
    <path d="M19 12H5M12 19l-7-7 7-7"/>
  </svg>
)

const IconFile = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" style={{ width: 14, height: 14 }}>
    <path d="M13 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V9z"/>
    <polyline points="13 2 13 9 20 9"/>
  </svg>
)

function formatDate(dateStr) {
  if (!dateStr) return ''
  const d = new Date(dateStr.endsWith('Z') ? dateStr : dateStr + 'Z')
  if (isNaN(d)) return ''
  return d.toLocaleDateString('en-US', {
    month: 'long', day: 'numeric', year: 'numeric',
    hour: '2-digit', minute: '2-digit'
  })
}

export default function NoteDetail() {
  const { noteId } = useParams()
  const navigate = useNavigate()
  const [note, setNote] = useState(null)
  const [loading, setLoading] = useState(true)
  const [deleting, setDeleting] = useState(false)
  const [confirmDelete, setConfirmDelete] = useState(false)

  useEffect(() => {
    notesApi.get(noteId)
      .then(res => {
        const data = res.data.notes ? res.data.notes[0] : res.data
        setNote(data)
      })
      .catch(() => navigate('/dashboard'))
      .finally(() => setLoading(false))
  }, [noteId])

  const handleDelete = async () => {
    if (!confirmDelete) { setConfirmDelete(true); return }
    setDeleting(true)
    try {
      await notesApi.delete(noteId)
      navigate('/dashboard')
    } catch {
      setDeleting(false)
      setConfirmDelete(false)
    }
  }

  const handleDownload = async (file) => {
    const res = await notesApi.downloadFile(file.id)
    window.open(res.data.download_url, '_blank', 'noopener,noreferrer')
  }

  if (loading) return (
    <Layout>
      <div style={{ display: 'flex', justifyContent: 'center', padding: 80 }}>
        <div className="spinner" />
      </div>
    </Layout>
  )

  if (!note) return null

  return (
    <Layout>
      <div style={{ maxWidth: 720 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 32 }}>
          <button className="btn btn-sm" onClick={() => navigate('/dashboard')}>
            <IconBack /> Back
          </button>
          <div style={{ flex: 1 }} />
          <button className="btn btn-sm" onClick={() => navigate(`/notes/${noteId}/edit`)}>
            <IconEdit /> Edit
          </button>
          <button
            className={`btn btn-sm ${confirmDelete ? 'btn-danger' : ''}`}
            onClick={handleDelete}
            disabled={deleting}
          >
            {deleting
              ? <span className="spinner" style={{ width: 14, height: 14 }} />
              : <><IconTrash /> {confirmDelete ? 'Confirm delete' : 'Delete'}</>
            }
          </button>
        </div>

        <div className="note-detail-header">
          <h1 className="note-detail-title">{note.title || 'Untitled'}</h1>
        </div>

        <div className="note-detail-meta">
          <span>Created {formatDate(note.created_at)}</span>
          {note.updated_at !== note.created_at && (
            <span>· Updated {formatDate(note.updated_at)}</span>
          )}
        </div>

        {note.tags?.length > 0 && (
          <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginBottom: 24 }}>
            {note.tags.map(tag => (
              <span key={tag.id} className="tag">{tag.name}</span>
            ))}
          </div>
        )}

        {note.content && (
          <div className="note-detail-body">{note.content}</div>
        )}

        {note.files?.length > 0 && (
          <div style={{ marginTop: 32, borderTop: '1px solid var(--border)', paddingTop: 20 }}>
            <div className="section-title" style={{ marginBottom: 12 }}>Attachments</div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                {note.files.map(file => (
                  <div
                    key={file.id}
                    onClick={() => handleDownload(file)}
                    style={{
                      display: 'flex', alignItems: 'center', gap: 10,
                      padding: '10px 14px', background: 'var(--bg-3)',
                      borderRadius: 'var(--radius)', border: '1px solid var(--border)',
                      color: 'var(--text-2)', fontSize: 13, cursor: 'pointer',
                      transition: 'border-color 0.15s'
                    }}
                    onMouseEnter={e => e.currentTarget.style.borderColor = 'var(--border-hover)'}
                    onMouseLeave={e => e.currentTarget.style.borderColor = 'var(--border)'}
                  >
                    <IconFile />
                    {file.original_name}
                    <span style={{ marginLeft: 'auto', fontSize: 12, color: 'var(--text-3)', fontFamily: 'var(--mono)' }}>
                      {file.file_type}
                    </span>
                  </div>
              ))}
              </div>
          </div>
        )}
      </div>
    </Layout>
  )
}
