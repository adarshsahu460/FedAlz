import { motion } from 'framer-motion'
import {
  FileText,
  Download,
  Trash2,
  Shield,
  CheckCircle,
  Clock,
  Brain
} from 'lucide-react'
import { useProcessingStore } from '../store'

export default function Results() {
  const { results, clearResults } = useProcessingStore()

  const handleExport = () => {
    const dataStr = JSON.stringify(results, null, 2)
    const blob = new Blob([dataStr], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `quantumfed_results_${new Date().toISOString().slice(0, 10)}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-3">
            <FileText className="w-7 h-7 text-primary-400" />
            Processing Results
          </h1>
          <p className="text-dark-400 mt-1">
            View all processed latent vectors from your MRI uploads
          </p>
        </div>
        
        {results.length > 0 && (
          <div className="flex gap-3">
            <button
              onClick={handleExport}
              className="flex items-center gap-2 px-4 py-2 bg-dark-700 hover:bg-dark-600 text-white rounded-xl border border-dark-600 transition-all"
            >
              <Download className="w-4 h-4" />
              Export JSON
            </button>
            <button
              onClick={clearResults}
              className="flex items-center gap-2 px-4 py-2 bg-red-500/10 hover:bg-red-500/20 text-red-400 rounded-xl border border-red-500/20 transition-all"
            >
              <Trash2 className="w-4 h-4" />
              Clear All
            </button>
          </div>
        )}
      </div>

      {/* Privacy Notice */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="bg-emerald-500/10 border border-emerald-500/20 rounded-2xl p-5"
      >
        <div className="flex items-center gap-3">
          <Shield className="w-6 h-6 text-emerald-400 flex-shrink-0" />
          <div>
            <p className="text-emerald-400 font-medium">Privacy Preserved</p>
            <p className="text-dark-400 text-sm">
              These are 8D latent vectors only — the original MRI data was never transmitted.
            </p>
          </div>
        </div>
      </motion.div>

      {/* Results List */}
      {results.length === 0 ? (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="bg-dark-800 border border-dark-700 rounded-2xl p-12 text-center"
        >
          <div className="w-20 h-20 bg-dark-700 rounded-2xl flex items-center justify-center mx-auto mb-4">
            <Brain className="w-10 h-10 text-dark-500" />
          </div>
          <h3 className="text-xl font-medium text-white mb-2">No Results Yet</h3>
          <p className="text-dark-400 mb-6">
            Upload an MRI scan or run the demo to see processing results here.
          </p>
          <a
            href="/upload"
            className="inline-flex items-center gap-2 px-6 py-3 bg-primary-600 hover:bg-primary-700 text-white font-medium rounded-xl transition-all"
          >
            Upload MRI
          </a>
        </motion.div>
      ) : (
        <div className="space-y-4">
          {results.map((result, index) => (
            <motion.div
              key={index}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.1 }}
              className="bg-dark-800 border border-dark-700 rounded-2xl p-6"
            >
              <div className="flex items-start justify-between mb-4">
                <div className="flex items-center gap-3">
                  <div className="w-12 h-12 bg-primary-500/20 rounded-xl flex items-center justify-center">
                    <Brain className="w-6 h-6 text-primary-400" />
                  </div>
                  <div>
                    <p className="font-medium text-white">
                      Result #{results.length - index}
                    </p>
                    <p className="text-sm text-dark-400 flex items-center gap-1">
                      <Clock className="w-3 h-3" />
                      {result.processing_time?.toFixed(2) || '~1.5'}s processing time
                    </p>
                  </div>
                </div>
                
                <div className="flex items-center gap-2">
                  <span className={`px-3 py-1 rounded-full text-xs font-medium ${
                    result.label === 'CN'
                      ? 'bg-emerald-500/20 text-emerald-400'
                      : 'bg-yellow-500/20 text-yellow-400'
                  }`}>
                    {result.label}
                  </span>
                  {result.uploaded && (
                    <span className="flex items-center gap-1 px-3 py-1 bg-primary-500/20 text-primary-400 rounded-full text-xs font-medium">
                      <CheckCircle className="w-3 h-3" />
                      Synced
                    </span>
                  )}
                </div>
              </div>

              <div className="grid md:grid-cols-2 gap-4">
                <div className="bg-dark-700/50 rounded-xl p-4">
                  <p className="text-xs text-dark-400 mb-1">Patient Hash (SHA-256)</p>
                  <code className="text-sm text-primary-400 break-all font-mono">
                    {result.patient_hash || 'anonymous'}
                  </code>
                </div>
                <div className="bg-dark-700/50 rounded-xl p-4">
                  <p className="text-xs text-dark-400 mb-1">Dimension</p>
                  <p className="text-white font-medium">{result.dimension || 8}D Latent Vector</p>
                </div>
              </div>

              <div className="mt-4 bg-dark-700/50 rounded-xl p-4">
                <p className="text-xs text-dark-400 mb-2">Latent Vector</p>
                <div className="flex flex-wrap gap-2">
                  {result.latent_vector?.map((val, i) => (
                    <span
                      key={i}
                      className={`px-2 py-1 rounded text-xs font-mono ${
                        val >= 0
                          ? 'bg-emerald-500/10 text-emerald-400'
                          : 'bg-red-500/10 text-red-400'
                      }`}
                    >
                      {typeof val === 'number' ? val.toFixed(4) : val}
                    </span>
                  ))}
                </div>
              </div>
            </motion.div>
          ))}
        </div>
      )}

      {/* Summary Stats */}
      {results.length > 0 && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.3 }}
          className="grid grid-cols-3 gap-4"
        >
          <div className="bg-dark-800 border border-dark-700 rounded-xl p-4 text-center">
            <p className="text-2xl font-bold text-white">{results.length}</p>
            <p className="text-sm text-dark-400">Total Processed</p>
          </div>
          <div className="bg-dark-800 border border-dark-700 rounded-xl p-4 text-center">
            <p className="text-2xl font-bold text-emerald-400">
              {results.filter(r => r.label === 'CN').length}
            </p>
            <p className="text-sm text-dark-400">Cognitively Normal</p>
          </div>
          <div className="bg-dark-800 border border-dark-700 rounded-xl p-4 text-center">
            <p className="text-2xl font-bold text-yellow-400">
              {results.filter(r => r.label === 'EMCI').length}
            </p>
            <p className="text-sm text-dark-400">Early MCI</p>
          </div>
        </motion.div>
      )}
    </div>
  )
}
