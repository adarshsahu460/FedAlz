import axios from 'axios'
import { useAuthStore } from './store'

const API_BASE = 'http://localhost:8001'
const FEDERATED_API = 'http://localhost:8000'

const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
})

const federatedApi = axios.create({
  baseURL: FEDERATED_API,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Add auth token to requests
api.interceptors.request.use((config) => {
  const token = useAuthStore.getState().token
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

federatedApi.interceptors.request.use((config) => {
  const token = useAuthStore.getState().token
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Auth API
export const authAPI = {
  login: async (email, password) => {
    const formData = new URLSearchParams()
    formData.append('username', email)
    formData.append('password', password)
    
    const response = await federatedApi.post('/api/v1/auth/login', formData, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    })
    return response.data
  },
  
  register: async (hospitalName, email, password) => {
    const response = await federatedApi.post('/api/v1/auth/register', {
      name: hospitalName,
      email,
      password,
    })
    return response.data
  },
  
  getProfile: async () => {
    const response = await federatedApi.get('/api/v1/auth/me')
    return response.data
  },
}

// Hospital Service API
export const hospitalAPI = {
  getHealth: async () => {
    const response = await api.get('/health')
    return response.data
  },
  
  getPipelineStatus: async () => {
    const response = await api.get('/api/v1/status/pipeline')
    return response.data
  },
  
  uploadMRI: async (file, patientId, label, onProgress) => {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('patient_id', patientId)
    formData.append('label', label)
    
    const response = await api.post('/api/v1/upload/mri', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (progressEvent) => {
        const progress = Math.round((progressEvent.loaded * 100) / progressEvent.total)
        if (onProgress) onProgress(progress)
      },
    })
    return response.data
  },
  
  processSimulated: async (numSamples = 1, label = 'CN') => {
    const response = await api.post('/api/v1/upload/simulated', null, {
      params: { num_samples: numSamples, label },
    })
    return response.data
  },
  
  runDemo: async (numSamples = 5) => {
    const response = await api.get('/api/v1/upload/demo', {
      params: { num_samples: numSamples },
    })
    return response.data
  },
}

// Federated Server API
export const federatedAPI = {
  getHealth: async () => {
    const response = await federatedApi.get('/health')
    return response.data
  },
  
  getStats: async () => {
    const response = await federatedApi.get('/api/v1/latent/stats')
    return response.data
  },
  
  submitVector: async (vectorData) => {
    const response = await federatedApi.post('/api/v1/latent/submit', vectorData)
    return response.data
  },
  
  // Classifier endpoints
  trainClassifier: async (minSamples = 10) => {
    const response = await federatedApi.post('/api/v1/latent/train', { min_samples: minSamples })
    return response.data
  },
  
  predict: async (latentVector) => {
    const response = await federatedApi.post('/api/v1/latent/predict', { latent_vector: latentVector })
    return response.data
  },
  
  getModelInfo: async () => {
    const response = await federatedApi.get('/api/v1/latent/model-info')
    return response.data
  },
}

export { api, federatedApi }
