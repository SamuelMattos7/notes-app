import { useState, useEffect, useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import Layout from '../components/Layout'
import { notesApi, tagsApi } from '../api/client'
import { useAuth } from '../context/AuthContext'

const IconSearch = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <circle cx="11" cy="11" r="8"/><path d="M21 21l-4.35-4.35"/>
  </svg>
)

const IconNote = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" style={{ width: 36, height: 36 }}>
    <path d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2"/>
    <rect x="9" y="3" width="6" height="4" rx="1"/>
    <path d="M9 12h6M9 16h4"/>
  </svg>
)

const IconPlus = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" style={{ width: 15, height: 15 }}>
    <path d="M12 5v14M5 12h14"/>
  </svg>
)

function formatDate(dateStr) {
  if (!dateStr) return ''
  const d = new Date(dateStr.endsWith('Z') ? dateStr : dateStr + 'Z')
  if (isNaN(d)) return ''
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
}

export default function Dashboard() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [notes, setNotes] = useState([])
  const [tags, setTags] = useState([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [activeTag, setActiveTag] = useState(null)

  useEffect(() => {
  if (!user) return
    notesApi.getAll(user.id).then((notesRes) => {
      const fetchedNotes = notesRes.data.notes || notesRes.data
      setNotes(fetchedNotes)

      // extract unique tags from notes
      const tagMap = {}
      fetchedNotes.forEach(note => {
        note.tags?.forEach(tag => {
          tagMap[tag.id] = tag
        })
      })
      setTags(Object.values(tagMap))
    }).finally(() => setLoading(false))
  }, [user])

  const filtered = useMemo(() => {
    let result = notes
    if (search) {
      const q = search.toLowerCase()
      result = result.filter(n =>
        n.title?.toLowerCase().includes(q) ||
        n.content?.toLowerCase().includes(q)
      )
    }
    if (activeTag) {
      result = result.filter(n =>
        n.tags?.some(t => t.id === activeTag)
      )
    }
    return result
  }, [notes, search, activeTag])

  return (
    <Layout>
      <div className="page-header">
        <h1 className="page-title">All notes</h1>
        <button className="btn btn-primary btn-sm" onClick={() => navigate('/notes/new')}>
          <IconPlus /> New note
        </button>
      </div>

      <div className="search-bar">
        <div className="search-input-wrap">
          <IconSearch />
          <input
            className="input"
            placeholder="Search notes…"
            value={search}
            onChange={e => setSearch(e.target.value)}
          />
        </div>
      </div>

      {tags.length > 0 && (
        <div className="tags-filter">
          <button
            className={`tag-filter-btn ${activeTag === null ? 'active' : ''}`}
            onClick={() => setActiveTag(null)}
          >
            all
          </button>
          {tags.map(tag => (
            <button
              key={tag.id}
              className={`tag-filter-btn ${activeTag === tag.id ? 'active' : ''}`}
              onClick={() => {
                setActiveTag(activeTag === tag.id ? null : tag.id)
              }}
            >
              {tag.name}
            </button>
          ))}
        </div>
      )}

      {loading ? (
        <div style={{ display: 'flex', justifyContent: 'center', padding: 60 }}>
          <div className="spinner" />
        </div>
      ) : filtered.length === 0 ? (
        <div className="empty-state">
          <IconNote />
          <p>{search || activeTag ? 'No notes match your search' : 'No notes yet — create your first one'}</p>
          {!search && !activeTag && (
            <button className="btn btn-sm" onClick={() => navigate('/notes/new')}>
              <IconPlus /> New note
            </button>
          )}
        </div>
      ) : (
        <div className="notes-grid">
          {filtered.map(note => (
            <div
              key={note.id}
              className="note-card"
              onClick={() => navigate(`/notes/${note.id}`)}
            >
              <div className="note-card-title">{note.title || 'Untitled'}</div>
              {note.content && (
                <div className="note-card-body">{note.content}</div>
              )}
              <div className="note-card-meta">
                <span className="note-card-date">{formatDate(note.created_at)}</span>
                {note.tags?.length > 0 && (
                  <div className="note-card-tags">
                    {note.tags.slice(0, 2).map(tag => (
                      <span key={tag.id} className="tag">{tag.name}</span>
                    ))}
                    {note.tags.length > 2 && (
                      <span className="tag">+{note.tags.length - 2}</span>
                    )}
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </Layout>
  )
}

