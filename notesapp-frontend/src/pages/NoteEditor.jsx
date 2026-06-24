import { useState, useEffect, useRef } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import Layout from '../components/Layout'
import { notesApi, tagsApi } from '../api/client'
import { useAuth } from '../context/AuthContext'

const IconBack = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" style={{ width: 15, height: 15 }}>
    <path d="M19 12H5M12 19l-7-7 7-7"/>
  </svg>
)

const IconX = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ width: 10, height: 10 }}>
    <path d="M18 6L6 18M6 6l12 12"/>
  </svg>
)

const IconPaperclip = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" style={{ width: 15, height: 15 }}>
    <path d="M21.44 11.05l-9.19 9.19a6 6 0 01-8.49-8.49l9.19-9.19a4 4 0 015.66 5.66l-9.2 9.19a2 2 0 01-2.83-2.83l8.49-8.48"/>
  </svg>
)

const IconTrash = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" style={{ width: 13, height: 13 }}>
    <polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14H6L5 6"/>
    <path d="M10 11v6M14 11v6M9 6V4h6v2"/>
  </svg>
)

export default function NoteEditor() {
  const { noteId } = useParams()
  const isEditing = Boolean(noteId)
  const navigate = useNavigate()
  const { user } = useAuth()
  const fileInputRef = useRef()

  const [title, setTitle] = useState('')
  const [content, setContent] = useState('')
  const [tags, setTags] = useState([])
  const [allTags, setAllTags] = useState([])
  const [tagInput, setTagInput] = useState('')
  const [suggestions, setSuggestions] = useState([])
  const [attachedFiles, setAttachedFiles] = useState([]) // existing files from API
  const [pendingFiles, setPendingFiles] = useState([])   // new files to upload
  const [deletingFileId, setDeletingFileId] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    tagsApi.getAll().then(res => {
      setAllTags(Array.isArray(res.data) ? res.data : [])
    }).catch(() => setAllTags([]))

    if (isEditing) {
      setLoading(true)
      notesApi.get(noteId)
        .then(res => {
          const note = res.data.notes ? res.data.notes[0] : res.data
          setTitle(note.title || '')
          setContent(note.content || '')
          setTags(note.tags?.map(t => t.name) || [])
          setAttachedFiles(note.files || [])
        })
        .catch(() => navigate('/dashboard'))
        .finally(() => setLoading(false))
    }
  }, [noteId])

  const handleTagInput = (e) => {
    const val = e.target.value
    setTagInput(val)
    if (val.trim()) {
      const q = val.toLowerCase()
      setSuggestions(allTags.filter(t => t.name.toLowerCase().includes(q) && !tags.includes(t.name)))
    } else {
      setSuggestions([])
    }
  }

  const addTag = (name) => {
    const trimmed = name.trim()
    if (!trimmed || tags.includes(trimmed)) { setTagInput(''); setSuggestions([]); return }
    setTags([...tags, trimmed])
    setTagInput('')
    setSuggestions([])
  }

  const handleTagKeyDown = (e) => {
    if ((e.key === 'Enter' || e.key === ',') && tagInput.trim()) { e.preventDefault(); addTag(tagInput.trim()) }
    if (e.key === 'Backspace' && !tagInput && tags.length > 0) setTags(tags.slice(0, -1))
  }

  const removeTag = (name) => setTags(tags.filter(t => t !== name))

  const handleFileSelect = (e) => {
    const selected = Array.from(e.target.files)
    setPendingFiles(prev => [...prev, ...selected])
    e.target.value = ''
  }

  const removePendingFile = (index) => {
    setPendingFiles(prev => prev.filter((_, i) => i !== index))
  }

  const handleDeleteAttachedFile = async (fileId) => {
    setDeletingFileId(fileId)
    try {
      await notesApi.deleteFile(fileId)
      setAttachedFiles(prev => prev.filter(f => f.id !== fileId))
    } catch {}
    finally { setDeletingFileId(null) }
  }

  const handleSave = async () => {
    if (!title.trim() && !content.trim()) { setError('Add a title or some content before saving'); return }
    setSaving(true)
    setError('')
    try {
      const payload = { title: title.trim() || 'Untitled', content: content.trim(), tags, user_id: user.id }
      let savedNote
      if (isEditing) {
        const res = await notesApi.update(noteId, payload)
        savedNote = res.data
      } else {
        const res = await notesApi.create(payload)
        savedNote = res.data
      }

      // upload pending files if any
      if (pendingFiles.length > 0) {
        const id = savedNote.id || noteId
        await notesApi.uploadFiles(id, pendingFiles)
      }

      navigate('/dashboard')
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to save note')
    } finally {
      setSaving(false)
    }
  }

  if (loading) return (
    <Layout>
      <div style={{ display: 'flex', justifyContent: 'center', padding: 80 }}>
        <div className="spinner" />
      </div>
    </Layout>
  )

  return (
    <Layout>
      <div className="note-editor">
        <div className="editor-toolbar">
          <button className="btn btn-sm" onClick={() => navigate(-1)}>
            <IconBack /> Back
          </button>
          <button className="btn btn-sm" onClick={() => fileInputRef.current.click()}>
            <IconPaperclip /> Attach
          </button>
          <input ref={fileInputRef} type="file" multiple style={{ display: 'none' }} onChange={handleFileSelect} />
          <div style={{ flex: 1 }} />
          {error && <span style={{ fontSize: 13, color: 'var(--danger)' }}>{error}</span>}
          <button className="btn btn-primary btn-sm" onClick={handleSave} disabled={saving}>
            {saving ? <span className="spinner" style={{ width: 14, height: 14 }} /> : isEditing ? 'Update' : 'Save'}
          </button>
        </div>

        <input
          className="note-title-input"
          placeholder="Note title…"
          value={title}
          onChange={e => setTitle(e.target.value)}
        />

        <div style={{ position: 'relative', marginBottom: 16 }}>
          <div className="tag-input-wrap">
            {tags.map(name => (
              <span key={name} className="tag tag-removable" onClick={() => removeTag(name)}>
                {name} <IconX />
              </span>
            ))}
            <input
              className="tag-input"
              placeholder={tags.length === 0 ? 'Add tags (press Enter)…' : ''}
              value={tagInput}
              onChange={handleTagInput}
              onKeyDown={handleTagKeyDown}
            />
          </div>
          {suggestions.length > 0 && (
            <div style={{
              position: 'absolute', top: '100%', left: 0, right: 0, zIndex: 10,
              background: 'var(--bg-3)', border: '1px solid var(--border)',
              borderRadius: 'var(--radius)', marginTop: 4, overflow: 'hidden'
            }}>
              {suggestions.map(s => (
                <div key={s.name}
                  style={{ padding: '8px 14px', fontSize: 13, cursor: 'pointer', color: 'var(--text-2)' }}
                  onMouseDown={() => addTag(s.name)}
                  onMouseEnter={e => e.currentTarget.style.background = 'var(--bg-4)'}
                  onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
                >
                  {s.name}
                </div>
              ))}
            </div>
          )}
        </div>

        <textarea
          className="note-body-input"
          placeholder="Start writing…"
          value={content}
          onChange={e => setContent(e.target.value)}
        />

        {/* Existing attached files */}
        {attachedFiles.length > 0 && (
          <div style={{ marginTop: 24, borderTop: '1px solid var(--border)', paddingTop: 16 }}>
            <div className="section-title" style={{ marginBottom: 10 }}>Attached files</div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              {attachedFiles.map(file => (
                <div key={file.id} style={{
                  display: 'flex', alignItems: 'center', justifyContent: 'space-between',
                  padding: '8px 12px', background: 'var(--bg-3)',
                  borderRadius: 'var(--radius)', border: '1px solid var(--border)'
                }}>
                  <span style={{ fontSize: 13, color: 'var(--text-2)' }}>{file.original_name}</span>
                  <button
                    className="btn btn-sm"
                    style={{ padding: '4px 8px', color: 'var(--danger)' }}
                    onClick={() => handleDeleteAttachedFile(file.id)}
                    disabled={deletingFileId === file.id}
                  >
                    {deletingFileId === file.id
                      ? <span className="spinner" style={{ width: 12, height: 12 }} />
                      : <IconTrash />
                    }
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Pending files to upload */}
        {pendingFiles.length > 0 && (
          <div style={{ marginTop: 16 }}>
            <div className="section-title" style={{ marginBottom: 10 }}>Files to upload</div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              {pendingFiles.map((file, i) => (
                <div key={i} style={{
                  display: 'flex', alignItems: 'center', justifyContent: 'space-between',
                  padding: '8px 12px', background: 'var(--accent-dim)',
                  borderRadius: 'var(--radius)', border: '1px solid var(--accent)',
                }}>
                  <span style={{ fontSize: 13, color: 'var(--accent)' }}>{file.name}</span>
                  <button
                    className="btn btn-sm"
                    style={{ padding: '4px 8px' }}
                    onClick={() => removePendingFile(i)}
                  >
                    <IconX />
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </Layout>
  )
}
