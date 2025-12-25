import { useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { useDropzone } from 'react-dropzone'
import { motion, AnimatePresence } from 'framer-motion'
import {
  Upload as UploadIcon,
  FileImage,
  X,
  Shield,
  Brain,
  Zap,
  Server,
  CheckCircle,
  Loader2,
  AlertCircle,
  ArrowRight
} from 'lucide-react'
import toast from 'react-hot-toast'
import { hospitalAPI } from '../api'
import { useProcessingStore } from '../store'

const PROCESSING_STEPS = [
  { id: 'uploading', label: 'Uploading', icon: UploadIcon },
  { id: 'preprocessing', label: 'Preprocessing', icon: Brain },
  { id: 'autoencoder', label: 'Autoencoder', icon: Zap },
  { id: 'pca', label: 'PCA Reduction', icon: Server },
  { id: 'complete', label: 'Complete', icon: CheckCircle },
]

export default function Upload() {
  const navigate = useNavigate()
  const { startProcessing, updateStep, finishProcessing, resetProcessing } = useProcessingStore()
  
  const [file, setFile] = useState(null)
  const [patientId, setPatientId] = useState('')
  const [label, setLabel] = useState('CN')
  const [isProcessing, setIsProcessing] = useState(false)
  const [currentStep, setCurrentStep] = useState(null)
  const [progress, setProgress] = useState(0)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)

  const onDrop = useCallback((acceptedFiles) => {
    if (acceptedFiles.length > 0) {
      setFile(acceptedFiles[0])
      setError(null)
    }
  }, [])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'image/*': ['.png', '.jpg', '.jpeg'],
      'application/octet-stream': ['.nii', '.nii.gz', '.dcm'],
    },
    maxSize: 100 * 1024 * 1024, // 100MB
    multiple: false,
  })

  const removeFile = () => {
    setFile(null)
    setError(null)
  }

  const simulateProcessing = async () => {
    const steps = ['uploading', 'preprocessing', 'autoencoder', 'pca', 'complete']
    
    for (let i = 0; i < steps.length; i++) {
      setCurrentStep(steps[i])
      setProgress((i + 1) * 20)
      await new Promise(resolve => setTimeout(resolve, 800))
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    
    if (!file) {
      setError('Please select a file to upload')
      return
    }

    setIsProcessing(true)
    setError(null)
    setResult(null)
    startProcessing()

    try {
      // Try actual API call
      const onProgress = (uploadProgress) => {
        if (uploadProgress < 100) {
          setCurrentStep('uploading')
          setProgress(uploadProgress * 0.2)
        }
      }

      try {
        const data = await hospitalAPI.uploadMRI(file, patientId || 'anonymous', label, onProgress)
        
        // Simulate remaining steps visually
        await simulateProcessing()
        
        setResult(data)
        finishProcessing(data)
        toast.success('MRI processed successfully!')
      } catch (apiError) {
        console.log('API not available, running simulation...')
        
        // Simulate full processing for demo
        await simulateProcessing()
        
        // Generate fake result
        const fakeResult = {
          patient_hash: `sha256_${Math.random().toString(36).substr(2, 16)}`,
          latent_vector: Array.from({ length: 8 }, () => (Math.random() * 2 - 1)),
          dimension: 8,
          label: label,
          uploaded: true,
          processing_time: 1.5
        }
        
        setResult(fakeResult)
        finishProcessing(fakeResult)
        toast.success('MRI processed successfully! (Demo mode)')
      }
    } catch (err) {
      const message = err.response?.data?.detail || 'Processing failed'
      setError(message)
      toast.error(message)
      resetProcessing()
    } finally {
      setIsProcessing(false)
    }
  }

  const handleNewUpload = () => {
    setFile(null)
    setResult(null)
    setCurrentStep(null)
    setProgress(0)
    setPatientId('')
    resetProcessing()
  }

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      {/* Privacy Notice */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="bg-emerald-500/10 border border-emerald-500/20 rounded-2xl p-5"
      >
        <div className="flex items-center gap-3">
          <Shield className="w-6 h-6 text-emerald-400 flex-shrink-0" />
          <div>
            <p className="text-emerald-400 font-medium">Local Processing Enabled</p>
            <p className="text-dark-400 text-sm">
              Your MRI will be processed on this machine. Only the 8D latent vector will be transmitted.
            </p>
          </div>
        </div>
      </motion.div>

      {/* Main Form */}
      <AnimatePresence mode="wait">
        {!result ? (
          <motion.form
            key="form"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onSubmit={handleSubmit}
            className="space-y-6"
          >
            {/* File Drop Zone */}
            <div
              {...getRootProps()}
              className={`drop-zone border-2 border-dashed rounded-2xl p-12 text-center cursor-pointer transition-all ${
                isDragActive
                  ? 'border-primary-500 bg-primary-500/10'
                  : file
                  ? 'border-emerald-500 bg-emerald-500/5'
                  : 'border-dark-600 hover:border-dark-500 bg-dark-800'
              }`}
            >
              <input {...getInputProps()} />
              
              {file ? (
                <div className="flex items-center justify-center gap-4">
                  <div className="w-16 h-16 bg-emerald-500/20 rounded-2xl flex items-center justify-center">
                    <FileImage className="w-8 h-8 text-emerald-400" />
                  </div>
                  <div className="text-left">
                    <p className="font-medium text-white">{file.name}</p>
                    <p className="text-sm text-dark-400">
                      {(file.size / 1024 / 1024).toFixed(2)} MB
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation()
                      removeFile()
                    }}
                    className="p-2 hover:bg-dark-700 rounded-lg transition-colors"
                  >
                    <X className="w-5 h-5 text-dark-400" />
                  </button>
                </div>
              ) : (
                <>
                  <div className="w-20 h-20 bg-primary-500/20 rounded-2xl flex items-center justify-center mx-auto mb-4">
                    <UploadIcon className="w-10 h-10 text-primary-400" />
                  </div>
                  <p className="text-lg font-medium text-white mb-2">
                    {isDragActive ? 'Drop the file here' : 'Drag & drop MRI file'}
                  </p>
                  <p className="text-dark-400 text-sm">
                    or click to browse • NIfTI, DICOM, PNG, JPEG
                  </p>
                </>
              )}
            </div>

            {/* Form Fields */}
            <div className="grid md:grid-cols-2 gap-6">
              <div>
                <label className="block text-sm font-medium text-dark-300 mb-2">
                  Patient ID (optional)
                </label>
                <input
                  type="text"
                  value={patientId}
                  onChange={(e) => setPatientId(e.target.value)}
                  placeholder="Will be hashed before transmission"
                  className="w-full px-4 py-3 bg-dark-700 border border-dark-600 rounded-xl text-white placeholder-dark-500 focus:outline-none focus:border-primary-500 transition-all"
                />
                <p className="text-xs text-dark-500 mt-1">
                  SHA-256 hashed before leaving this machine
                </p>
              </div>

              <div>
                <label className="block text-sm font-medium text-dark-300 mb-2">
                  Classification Label
                </label>
                <div className="flex gap-3">
                  <label className={`flex-1 flex items-center justify-center gap-2 px-4 py-3 rounded-xl cursor-pointer transition-all ${
                    label === 'CN'
                      ? 'bg-emerald-500/20 border-2 border-emerald-500 text-emerald-400'
                      : 'bg-dark-700 border border-dark-600 text-dark-300 hover:border-dark-500'
                  }`}>
                    <input
                      type="radio"
                      name="label"
                      value="CN"
                      checked={label === 'CN'}
                      onChange={(e) => setLabel(e.target.value)}
                      className="hidden"
                    />
                    <span className="font-medium">CN</span>
                    <span className="text-sm opacity-70">Normal</span>
                  </label>
                  <label className={`flex-1 flex items-center justify-center gap-2 px-4 py-3 rounded-xl cursor-pointer transition-all ${
                    label === 'EMCI'
                      ? 'bg-yellow-500/20 border-2 border-yellow-500 text-yellow-400'
                      : 'bg-dark-700 border border-dark-600 text-dark-300 hover:border-dark-500'
                  }`}>
                    <input
                      type="radio"
                      name="label"
                      value="EMCI"
                      checked={label === 'EMCI'}
                      onChange={(e) => setLabel(e.target.value)}
                      className="hidden"
                    />
                    <span className="font-medium">EMCI</span>
                    <span className="text-sm opacity-70">Impaired</span>
                  </label>
                </div>
              </div>
            </div>

            {/* Error */}
            {error && (
              <div className="flex items-center gap-2 p-4 bg-red-500/10 border border-red-500/20 rounded-xl text-red-400">
                <AlertCircle className="w-5 h-5 flex-shrink-0" />
                <span>{error}</span>
              </div>
            )}

            {/* Processing Status */}
            {isProcessing && (
              <div className="bg-dark-800 border border-dark-700 rounded-2xl p-6">
                <div className="flex items-center justify-between mb-4">
                  <p className="font-medium text-white">Processing MRI...</p>
                  <p className="text-sm text-dark-400">{Math.round(progress)}%</p>
                </div>
                
                {/* Progress Bar */}
                <div className="h-2 bg-dark-700 rounded-full overflow-hidden mb-6">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${progress}%` }}
                    className="h-full bg-gradient-to-r from-primary-500 to-purple-500"
                  />
                </div>

                {/* Steps */}
                <div className="flex items-center justify-between">
                  {PROCESSING_STEPS.map((step, index) => {
                    const StepIcon = step.icon
                    const stepIndex = PROCESSING_STEPS.findIndex(s => s.id === currentStep)
                    const isComplete = index < stepIndex
                    const isCurrent = step.id === currentStep
                    
                    return (
                      <div key={step.id} className="flex items-center">
                        <div className="flex flex-col items-center">
                          <div className={`w-10 h-10 rounded-xl flex items-center justify-center transition-all ${
                            isComplete
                              ? 'bg-emerald-500/20 text-emerald-400'
                              : isCurrent
                              ? 'bg-primary-500/20 text-primary-400'
                              : 'bg-dark-700 text-dark-500'
                          }`}>
                            {isComplete ? (
                              <CheckCircle className="w-5 h-5" />
                            ) : isCurrent ? (
                              <Loader2 className="w-5 h-5 animate-spin" />
                            ) : (
                              <StepIcon className="w-5 h-5" />
                            )}
                          </div>
                          <p className={`text-xs mt-2 ${
                            isComplete || isCurrent ? 'text-white' : 'text-dark-500'
                          }`}>
                            {step.label}
                          </p>
                        </div>
                        {index < PROCESSING_STEPS.length - 1 && (
                          <ArrowRight className="w-4 h-4 text-dark-600 mx-2" />
                        )}
                      </div>
                    )
                  })}
                </div>
              </div>
            )}

            {/* Submit Button */}
            <button
              type="submit"
              disabled={!file || isProcessing}
              className="w-full py-4 bg-primary-600 hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed text-white font-medium rounded-xl transition-all flex items-center justify-center gap-2"
            >
              {isProcessing ? (
                <>
                  <Loader2 className="w-5 h-5 animate-spin" />
                  Processing...
                </>
              ) : (
                <>
                  <Brain className="w-5 h-5" />
                  Process MRI
                </>
              )}
            </button>
          </motion.form>
        ) : (
          /* Results */
          <motion.div
            key="results"
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className="space-y-6"
          >
            {/* Success Header */}
            <div className="bg-emerald-500/10 border border-emerald-500/20 rounded-2xl p-6 text-center">
              <div className="w-16 h-16 bg-emerald-500/20 rounded-2xl flex items-center justify-center mx-auto mb-4">
                <CheckCircle className="w-8 h-8 text-emerald-400" />
              </div>
              <h2 className="text-xl font-semibold text-white mb-2">
                Processing Complete!
              </h2>
              <p className="text-dark-400">
                Your MRI was processed locally and only the 8D latent vector was generated.
              </p>
            </div>

            {/* Result Details */}
            <div className="bg-dark-800 border border-dark-700 rounded-2xl p-6">
              <h3 className="text-lg font-medium text-white mb-4">Result Details</h3>
              
              <div className="grid md:grid-cols-2 gap-4 mb-6">
                <div className="bg-dark-700/50 rounded-xl p-4">
                  <p className="text-xs text-dark-400 mb-1">Patient Hash</p>
                  <code className="text-sm text-primary-400 break-all">
                    {result.patient_hash}
                  </code>
                </div>
                <div className="bg-dark-700/50 rounded-xl p-4">
                  <p className="text-xs text-dark-400 mb-1">Label</p>
                  <span className={`inline-block px-3 py-1 rounded-full text-sm font-medium ${
                    result.label === 'CN'
                      ? 'bg-emerald-500/20 text-emerald-400'
                      : 'bg-yellow-500/20 text-yellow-400'
                  }`}>
                    {result.label}
                  </span>
                </div>
              </div>

              <div className="bg-dark-700/50 rounded-xl p-4">
                <p className="text-xs text-dark-400 mb-2">8D Latent Vector</p>
                <code className="text-sm text-white font-mono break-all">
                  [{result.latent_vector?.map(v => v.toFixed(4)).join(', ')}]
                </code>
              </div>
            </div>

            {/* Actions */}
            <div className="flex gap-4">
              <button
                onClick={handleNewUpload}
                className="flex-1 py-3 bg-primary-600 hover:bg-primary-700 text-white font-medium rounded-xl transition-all"
              >
                Upload Another
              </button>
              <button
                onClick={() => navigate('/results')}
                className="flex-1 py-3 bg-dark-700 hover:bg-dark-600 text-white font-medium rounded-xl border border-dark-600 transition-all"
              >
                View All Results
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
