import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('token')
      window.location.href = '/login'
    }
    return Promise.reject(err)
  }
)

export const authApi = {
  register: (data) => api.post('/users', data),
  login: (data) => {
    const form = new URLSearchParams()
    form.append('username', data.username)
    form.append('password', data.password)
    return api.post('/users/token', form, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
    })
  },
  me: () => api.get('/users/me'),
  forgotPassword: (email) => api.post('/users/forgot-password', { email }),
  resetPassword: (data) => api.post('/users/reset-password', data),
  updateUser: (id, data) => api.patch(`/users/${id}`, data),
  changePassword: (data) => api.patch('/users/me/password', data),
  deleteUser: (id) => api.delete(`/users/${id}`),
  uploadPicture: (userId, file) => {
    const form = new FormData()
    form.append('file', file)
    return api.patch(`/users/${userId}/picture`, form, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },
  deletePicture: (userId) => api.delete(`/users/${userId}/delete_picture`),
}

export const notesApi = {
  getAll: (userId, skip = 0, limit = 100) => api.get(`/notes/${userId}`, { params: { skip, limit } }),
  get: (noteId) => api.get(`/notes/note/${noteId}`),
  create: (data) => api.post('/notes', data),
  update: (noteId, data) => api.patch(`/notes/${noteId}`, data),
  delete: (noteId) => api.delete(`/notes/${noteId}`),
  uploadFiles: async (noteId, files) => {
  const results = []
  for (const file of files) {
    const form = new FormData()
    form.append('file', file)  // 'file' not 'files'
    const res = await api.post(`/notes/${noteId}/files`, form, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    results.push(res.data)
  }
    return results
  },
  deleteFile: (fileId) => api.delete(`/notes/files/${fileId}`),
  downloadFile: (fileId) => api.get(`/notes/files/${fileId}/download`),
}

export const tagsApi = {
  getAll: () => api.get('/tags/all-tags'),
  delete: (tagId) => api.delete(`/tags/${tagId}`),
}

export default api
