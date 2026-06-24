import { useState, useEffect, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import Layout from '../components/Layout'
import { authApi, tagsApi } from '../api/client'
import { useAuth } from '../context/AuthContext'

const IconX = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ width: 11, height: 11 }}>
    <path d="M18 6L6 18M6 6l12 12"/>
  </svg>
)

const IconCamera = () => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" style={{ width: 16, height: 16 }}>
    <path d="M23 19a2 2 0 01-2 2H3a2 2 0 01-2-2V8a2 2 0 012-2h4l2-3h6l2 3h4a2 2 0 012 2z"/>
    <circle cx="12" cy="13" r="4"/>
  </svg>
)

export default function Profile() {
  const { user, refreshUser, logout } = useAuth()
  const navigate = useNavigate()
  const picInputRef = useRef()

  const [profile, setProfile] = useState({ username: user?.username || '', email: user?.email || '' })
  const [profileMsg, setProfileMsg] = useState(null)
  const [profileLoading, setProfileLoading] = useState(false)

  const [passwords, setPasswords] = useState({ current_password: '', new_password: '', confirm: '' })
  const [passMsg, setPassMsg] = useState(null)
  const [passLoading, setPassLoading] = useState(false)

  const [tags, setTags] = useState([])
  const [tagsLoading, setTagsLoading] = useState(true)
  const [deletingTagId, setDeletingTagId] = useState(null)

  const [picLoading, setPicLoading] = useState(false)
  const [picMsg, setPicMsg] = useState(null)

  const [confirmDelete, setConfirmDelete] = useState(false)
  const [deleteLoading, setDeleteLoading] = useState(false)

  useEffect(() => {
    tagsApi.getAll()
      .then(res => setTags(Array.isArray(res.data) ? res.data : []))
      .catch(() => setTags([]))
      .finally(() => setTagsLoading(false))
  }, [])

  const handleProfileSave = async (e) => {
    e.preventDefault()
    setProfileMsg(null)
    setProfileLoading(true)
    try {
      await authApi.updateUser(user.id, { username: profile.username, email: profile.email })
      await refreshUser()
      setProfileMsg({ type: 'success', text: 'Profile updated' })
    } catch (err) {
      setProfileMsg({ type: 'error', text: err.response?.data?.detail || 'Update failed' })
    } finally {
      setProfileLoading(false)
    }
  }

  const handlePasswordChange = async (e) => {
    e.preventDefault()
    setPassMsg(null)
    if (passwords.new_password !== passwords.confirm) {
      setPassMsg({ type: 'error', text: 'Passwords do not match' })
      return
    }
    setPassLoading(true)
    try {
      await authApi.changePassword({
        current_password: passwords.current_password,
        new_password: passwords.new_password
      })
      setPassMsg({ type: 'success', text: 'Password changed' })
      setPasswords({ current_password: '', new_password: '', confirm: '' })
    } catch (err) {
      setPassMsg({ type: 'error', text: err.response?.data?.detail || 'Password change failed' })
    } finally {
      setPassLoading(false)
    }
  }

  const handlePictureUpload = async (e) => {
    const file = e.target.files[0]
    if (!file) return
    setPicMsg(null)
    setPicLoading(true)
    try {
      await authApi.uploadPicture(user.id, file)
      await refreshUser()
      setPicMsg({ type: 'success', text: 'Picture updated' })
    } catch (err) {
      setPicMsg({ type: 'error', text: err.response?.data?.detail || 'Upload failed' })
    } finally {
      setPicLoading(false)
    }
  }

  const handleDeletePicture = async () => {
    setPicMsg(null)
    setPicLoading(true)
    try {
      await authApi.deletePicture(user.id)
      await refreshUser()
      setPicMsg({ type: 'success', text: 'Picture removed' })
    } catch (err) {
      setPicMsg({ type: 'error', text: err.response?.data?.detail || 'Delete failed' })
    } finally {
      setPicLoading(false)
    }
  }

  const handleDeleteTag = async (tagId) => {
    setDeletingTagId(tagId)
    try {
      await tagsApi.delete(tagId)
      setTags(tags.filter(t => t.id !== tagId))
    } catch {}
    finally { setDeletingTagId(null) }
  }

  const handleDeleteAccount = async () => {
    if (!confirmDelete) { setConfirmDelete(true); return }
    setDeleteLoading(true)
    try {
      await authApi.deleteUser(user.id)
      logout()
      navigate('/login')
    } catch {
      setDeleteLoading(false)
      setConfirmDelete(false)
    }
  }

  const initials = user?.username?.slice(0, 2).toUpperCase() || '??'
  const hasCustomPicture = user?.image_file && user.image_file !== 'default.png'

  return (
    <Layout>
      <div className="profile-section">

        {/* Profile picture */}
        <div className="profile-header">
          <div style={{ position: 'relative', display: 'inline-block' }}>
            {user?.image_path ? (
              <img
                src={user.image_path}
                alt="avatar"
                style={{ width: 56, height: 56, borderRadius: '50%', objectFit: 'cover', border: '1px solid var(--border)' }}
              />
              ) : (
                <div className="profile-avatar">{initials}</div>
              )}
            <button
              onClick={() => picInputRef.current.click()}
              disabled={picLoading}
              style={{
                position: 'absolute', bottom: 0, right: 0,
                width: 22, height: 22, borderRadius: '50%',
                background: 'var(--accent)', border: 'none',
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                cursor: 'pointer', color: '#fff'
              }}
            >
              <IconCamera />
            </button>
            <input ref={picInputRef} type="file" accept="image/*" style={{ display: 'none' }} onChange={handlePictureUpload} />
          </div>
          <div>
            <div className="profile-name">{user?.username}</div>
            <div className="profile-email">{user?.email}</div>
            {hasCustomPicture && (
              <button
                className="btn btn-sm"
                style={{ marginTop: 6, fontSize: 12, padding: '3px 10px' }}
                onClick={handleDeletePicture}
                disabled={picLoading}
              >
                Remove picture
              </button>
            )}
          </div>
        </div>
        {picMsg && <div className={`alert alert-${picMsg.type}`} style={{ marginBottom: 20 }}>{picMsg.text}</div>}

        <div style={{ marginBottom: 36 }}>
          <div className="section-title">Profile</div>
          {profileMsg && <div className={`alert alert-${profileMsg.type}`}>{profileMsg.text}</div>}
          <form onSubmit={handleProfileSave}>
            <div className="field">
              <label className="label">Username</label>
              <input className="input" value={profile.username} onChange={e => setProfile({ ...profile, username: e.target.value })} />
            </div>
            <div className="field">
              <label className="label">Email</label>
              <input className="input" type="email" value={profile.email} onChange={e => setProfile({ ...profile, email: e.target.value })} />
            </div>
            <button className="btn btn-primary btn-sm" disabled={profileLoading}>
              {profileLoading ? <span className="spinner" style={{ width: 14, height: 14 }} /> : 'Save changes'}
            </button>
          </form>
        </div>

        <hr className="divider" />

        <div style={{ marginBottom: 36 }}>
          <div className="section-title">Change password</div>
          {passMsg && <div className={`alert alert-${passMsg.type}`}>{passMsg.text}</div>}
          <form onSubmit={handlePasswordChange}>
            <div className="field">
              <label className="label">Current password</label>
              <input className="input" type="password" placeholder="••••••••" value={passwords.current_password} onChange={e => setPasswords({ ...passwords, current_password: e.target.value })} required />
            </div>
            <div className="field">
              <label className="label">New password</label>
              <input className="input" type="password" placeholder="••••••••" value={passwords.new_password} onChange={e => setPasswords({ ...passwords, new_password: e.target.value })} required />
            </div>
            <div className="field">
              <label className="label">Confirm new password</label>
              <input className="input" type="password" placeholder="••••••••" value={passwords.confirm} onChange={e => setPasswords({ ...passwords, confirm: e.target.value })} required />
            </div>
            <button className="btn btn-primary btn-sm" disabled={passLoading}>
              {passLoading ? <span className="spinner" style={{ width: 14, height: 14 }} /> : 'Update password'}
            </button>
          </form>
        </div>

        <hr className="divider" />

        <div style={{ marginBottom: 36 }}>
          <div className="section-title">Manage tags</div>
          {tagsLoading ? (
            <div className="spinner" />
          ) : tags.length === 0 ? (
            <p style={{ fontSize: 13, color: 'var(--text-3)' }}>No tags yet.</p>
          ) : (
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
              {tags.map(tag => (
                <span key={tag.id} className="tag" style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                  {tag.name}
                  <button
                    onClick={() => handleDeleteTag(tag.id)}
                    disabled={deletingTagId === tag.id}
                    style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'inherit', padding: 0, display: 'flex', alignItems: 'center' }}
                  >
                    {deletingTagId === tag.id ? <span className="spinner" style={{ width: 10, height: 10 }} /> : <IconX />}
                  </button>
                </span>
              ))}
            </div>
          )}
        </div>

        <hr className="divider" />

        <div>
          <div className="section-title" style={{ color: 'var(--danger)' }}>Danger zone</div>
          <p style={{ fontSize: 13, color: 'var(--text-2)', marginBottom: 14 }}>
            Permanently delete your account and all notes. This cannot be undone.
          </p>
          <button className={`btn btn-sm ${confirmDelete ? 'btn-danger' : ''}`} onClick={handleDeleteAccount} disabled={deleteLoading}>
            {deleteLoading
              ? <span className="spinner" style={{ width: 14, height: 14 }} />
              : confirmDelete ? 'Click again to confirm' : 'Delete account'
            }
          </button>
        </div>
      </div>
    </Layout>
  )
}
