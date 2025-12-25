import { create } from 'zustand'
import { persist, createJSONStorage } from 'zustand/middleware'

// Auth store
export const useAuthStore = create(
  persist(
    (set, get) => ({
      user: null,
      token: null,
      isAuthenticated: false,
      
      login: (user, token) => {
        set({ user, token, isAuthenticated: true })
      },
      
      logout: () => {
        set({ user: null, token: null, isAuthenticated: false })
      },
      
      getToken: () => get().token,
    }),
    {
      name: 'quantumfed-auth',
      storage: createJSONStorage(() => localStorage),
    }
  )
)

// Processing store
export const useProcessingStore = create(
  persist(
    (set) => ({
      isProcessing: false,
      currentStep: null,
      progress: 0,
      results: [],
      
      startProcessing: () => {
        set({ isProcessing: true, currentStep: 'uploading', progress: 0 })
      },
      
      updateStep: (step, progress) => {
        set({ currentStep: step, progress })
      },
      
      finishProcessing: (result) => {
        set((state) => ({
          isProcessing: false,
          currentStep: 'complete',
          progress: 100,
          results: [result, ...state.results],
        }))
      },
      
      resetProcessing: () => {
        set({ isProcessing: false, currentStep: null, progress: 0 })
      },
      
      clearResults: () => {
        set({ results: [] })
      },
    }),
    {
      name: 'quantumfed-processing',
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({ results: state.results }),
    }
  )
)
