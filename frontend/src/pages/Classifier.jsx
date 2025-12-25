import { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
  Brain,
  Zap,
  Activity,
  TrendingUp,
  AlertCircle,
  CheckCircle,
  RefreshCw,
  Target,
  BarChart3,
  Cpu
} from 'lucide-react'
import { federatedAPI } from '../api'
import { useProcessingStore } from '../store'

export default function Classifier() {
  const { results } = useProcessingStore()
  const [modelInfo, setModelInfo] = useState(null)
  const [loading, setLoading] = useState(false)
  const [training, setTraining] = useState(false)
  const [predicting, setPredicting] = useState(false)
  const [error, setError] = useState(null)
  const [trainResult, setTrainResult] = useState(null)
  const [predictions, setPredictions] = useState([])

  useEffect(() => {
    loadModelInfo()
  }, [])

  const loadModelInfo = async () => {
    setLoading(true)
    try {
      const info = await federatedAPI.getModelInfo()
      setModelInfo(info)
      setError(null)
    } catch (err) {
      setError('Failed to load model info')
    } finally {
      setLoading(false)
    }
  }

  const handleTrain = async () => {
    setTraining(true)
    setError(null)
    setTrainResult(null)
    try {
      const result = await federatedAPI.trainClassifier(10)
      setTrainResult(result)
      if (result.success) {
        await loadModelInfo()
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Training failed')
    } finally {
      setTraining(false)
    }
  }

  const handlePredictLatest = async () => {
    if (results.length === 0) {
      setError('No latent vectors available. Upload an MRI first.')
      return
    }
    
    setPredicting(true)
    setError(null)
    try {
      const latestResult = results[0]
      const prediction = await federatedAPI.predict(latestResult.latent_vector)
      setPredictions(prev => [{
        ...prediction,
        patient_hash: latestResult.patient_hash,
        timestamp: new Date().toISOString()
      }, ...prev])
    } catch (err) {
      setError(err.response?.data?.detail || 'Prediction failed')
    } finally {
      setPredicting(false)
    }
  }

  const handlePredictAll = async () => {
    if (results.length === 0) {
      setError('No latent vectors available')
      return
    }
    
    setPredicting(true)
    setError(null)
    try {
      const newPredictions = []
      for (const result of results) {
        const prediction = await federatedAPI.predict(result.latent_vector)
        newPredictions.push({
          ...prediction,
          patient_hash: result.patient_hash,
          actual_label: result.label,
          timestamp: new Date().toISOString()
        })
      }
      setPredictions(newPredictions)
    } catch (err) {
      setError(err.response?.data?.detail || 'Prediction failed')
    } finally {
      setPredicting(false)
    }
  }

  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-white flex items-center gap-3">
          <Cpu className="w-7 h-7 text-primary-400" />
          SVM Classifier
        </h1>
        <p className="text-dark-400 mt-1">
          Train and run predictions using the federated SVM model
        </p>
      </div>

      {/* Error Display */}
      <AnimatePresence>
        {error && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            className="bg-red-500/10 border border-red-500/20 rounded-xl p-4"
          >
            <div className="flex items-center gap-3">
              <AlertCircle className="w-5 h-5 text-red-400" />
              <p className="text-red-400">{error}</p>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Model Info Card */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="bg-dark-800 border border-dark-700 rounded-2xl p-6"
      >
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 bg-primary-500/20 rounded-xl flex items-center justify-center">
              <Brain className="w-6 h-6 text-primary-400" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-white">Model Status</h2>
              <p className="text-sm text-dark-400">
                {modelInfo?.is_trained ? 'Trained and ready' : 'Not trained yet'}
              </p>
            </div>
          </div>
          
          <button
            onClick={loadModelInfo}
            disabled={loading}
            className="p-2 hover:bg-dark-700 rounded-lg transition-colors"
          >
            <RefreshCw className={`w-5 h-5 text-dark-400 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
          <div className="bg-dark-700/50 rounded-xl p-4">
            <p className="text-xs text-dark-400 mb-1">Kernel</p>
            <p className="text-white font-medium uppercase">
              {modelInfo?.kernel || 'RBF'}
            </p>
          </div>
          <div className="bg-dark-700/50 rounded-xl p-4">
            <p className="text-xs text-dark-400 mb-1">Input Dimension</p>
            <p className="text-white font-medium">
              {modelInfo?.feature_dimension || 8}D
            </p>
          </div>
          <div className="bg-dark-700/50 rounded-xl p-4">
            <p className="text-xs text-dark-400 mb-1">Status</p>
            <p className={`font-medium flex items-center gap-1 ${
              modelInfo?.is_trained ? 'text-emerald-400' : 'text-yellow-400'
            }`}>
              {modelInfo?.is_trained ? (
                <>
                  <CheckCircle className="w-4 h-4" />
                  Trained
                </>
              ) : (
                <>
                  <AlertCircle className="w-4 h-4" />
                  Untrained
                </>
              )}
            </p>
          </div>
          <div className="bg-dark-700/50 rounded-xl p-4">
            <p className="text-xs text-dark-400 mb-1">Classes</p>
            <p className="text-white font-medium">
              {modelInfo?.classes?.join(', ') || 'CN, EMCI'}
            </p>
          </div>
        </div>

        {/* Training Stats */}
        {modelInfo?.training_stats && (
          <div className="bg-dark-700/50 rounded-xl p-4 mb-6">
            <h3 className="text-sm font-medium text-dark-300 mb-3 flex items-center gap-2">
              <BarChart3 className="w-4 h-4" />
              Training Statistics
            </h3>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div>
                <p className="text-xs text-dark-400">Accuracy</p>
                <p className="text-xl font-bold text-emerald-400">
                  {(modelInfo.training_stats.accuracy * 100).toFixed(1)}%
                </p>
              </div>
              <div>
                <p className="text-xs text-dark-400">CV Score</p>
                <p className="text-xl font-bold text-primary-400">
                  {(modelInfo.training_stats.cv_mean * 100).toFixed(1)}%
                </p>
              </div>
              <div>
                <p className="text-xs text-dark-400">Samples</p>
                <p className="text-xl font-bold text-white">
                  {modelInfo.training_stats.num_samples}
                </p>
              </div>
              <div>
                <p className="text-xs text-dark-400">Support Vectors</p>
                <p className="text-xl font-bold text-white">
                  {modelInfo.training_stats.num_support_vectors}
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Train Button */}
        <button
          onClick={handleTrain}
          disabled={training}
          className="w-full flex items-center justify-center gap-2 py-3 bg-gradient-to-r from-primary-600 to-secondary-600 hover:from-primary-700 hover:to-secondary-700 text-white font-medium rounded-xl transition-all disabled:opacity-50"
        >
          {training ? (
            <>
              <RefreshCw className="w-5 h-5 animate-spin" />
              Training SVM...
            </>
          ) : (
            <>
              <Zap className="w-5 h-5" />
              Train on Collected Vectors
            </>
          )}
        </button>

        {/* Training Result */}
        <AnimatePresence>
          {trainResult && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              className={`mt-4 p-4 rounded-xl ${
                trainResult.success
                  ? 'bg-emerald-500/10 border border-emerald-500/20'
                  : 'bg-yellow-500/10 border border-yellow-500/20'
              }`}
            >
              <p className={trainResult.success ? 'text-emerald-400' : 'text-yellow-400'}>
                {trainResult.message}
              </p>
            </motion.div>
          )}
        </AnimatePresence>
      </motion.div>

      {/* Prediction Section */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        className="bg-dark-800 border border-dark-700 rounded-2xl p-6"
      >
        <div className="flex items-center gap-3 mb-6">
          <div className="w-12 h-12 bg-secondary-500/20 rounded-xl flex items-center justify-center">
            <Target className="w-6 h-6 text-secondary-400" />
          </div>
          <div>
            <h2 className="text-lg font-semibold text-white">Run Predictions</h2>
            <p className="text-sm text-dark-400">
              Classify latent vectors as CN or EMCI
            </p>
          </div>
        </div>

        <div className="flex gap-4 mb-6">
          <button
            onClick={handlePredictLatest}
            disabled={predicting || !modelInfo?.is_trained}
            className="flex-1 flex items-center justify-center gap-2 py-3 bg-secondary-600 hover:bg-secondary-700 text-white font-medium rounded-xl transition-all disabled:opacity-50"
          >
            <Activity className="w-5 h-5" />
            Predict Latest
          </button>
          <button
            onClick={handlePredictAll}
            disabled={predicting || !modelInfo?.is_trained}
            className="flex-1 flex items-center justify-center gap-2 py-3 bg-dark-700 hover:bg-dark-600 text-white font-medium rounded-xl border border-dark-600 transition-all disabled:opacity-50"
          >
            <TrendingUp className="w-5 h-5" />
            Predict All ({results.length})
          </button>
        </div>

        {/* Predictions List */}
        {predictions.length > 0 && (
          <div className="space-y-3">
            <h3 className="text-sm font-medium text-dark-300">Prediction Results</h3>
            {predictions.map((pred, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: i * 0.05 }}
                className="bg-dark-700/50 rounded-xl p-4"
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-4">
                    <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${
                      pred.prediction === 'CN'
                        ? 'bg-emerald-500/20'
                        : 'bg-yellow-500/20'
                    }`}>
                      <Brain className={`w-5 h-5 ${
                        pred.prediction === 'CN'
                          ? 'text-emerald-400'
                          : 'text-yellow-400'
                      }`} />
                    </div>
                    <div>
                      <p className="text-white font-medium">
                        {pred.prediction === 'CN' ? 'Cognitively Normal' : 'Early MCI'}
                      </p>
                      <p className="text-xs text-dark-400">
                        {pred.patient_hash?.slice(0, 16)}...
                      </p>
                    </div>
                  </div>
                  
                  <div className="text-right">
                    <p className="text-lg font-bold text-primary-400">
                      {(pred.confidence * 100).toFixed(1)}%
                    </p>
                    <p className="text-xs text-dark-400">confidence</p>
                  </div>
                </div>

                {/* Probability Bar */}
                <div className="mt-3 flex items-center gap-2">
                  <span className="text-xs text-dark-400 w-10">CN</span>
                  <div className="flex-1 h-2 bg-dark-600 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-emerald-500 to-yellow-500"
                      style={{ width: `${(pred.probabilities?.CN || 0.5) * 100}%` }}
                    />
                  </div>
                  <span className="text-xs text-dark-400 w-10">EMCI</span>
                </div>
              </motion.div>
            ))}
          </div>
        )}

        {predictions.length === 0 && (
          <div className="text-center py-8 text-dark-400">
            <Target className="w-12 h-12 mx-auto mb-3 opacity-50" />
            <p>No predictions yet. Train the model and run predictions on your latent vectors.</p>
          </div>
        )}
      </motion.div>
    </div>
  )
}
