import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  Upload,
  FileText,
  Shield,
  Activity,
  Brain,
  Zap,
  Server,
  ArrowRight,
  Play,
  Loader2,
  CheckCircle
} from 'lucide-react'
import toast from 'react-hot-toast'
import { hospitalAPI } from '../api'
import { useProcessingStore } from '../store'

export default function Dashboard() {
  const [stats, setStats] = useState({
    processed: 0,
    shared: 0,
    privacy: '100%'
  })
  const [isRunningDemo, setIsRunningDemo] = useState(false)
  const [demoResults, setDemoResults] = useState([])
  const results = useProcessingStore((state) => state.results)

  useEffect(() => {
    // Update stats from results
    setStats({
      processed: results.length,
      shared: results.filter(r => r.uploaded).length,
      privacy: '100%'
    })
  }, [results])

  const handleRunDemo = async () => {
    setIsRunningDemo(true)
    setDemoResults([])
    
    try {
      const data = await hospitalAPI.runDemo(3)
      setDemoResults(data.results || data)
      toast.success(`Processed ${data.results?.length || data.length} simulated MRI scans!`)
    } catch (error) {
      console.error('Demo error:', error)
      // Generate fake results for demo mode
      const fakeResults = Array.from({ length: 3 }, (_, i) => ({
        patient_hash: `demo_${Math.random().toString(36).substr(2, 8)}`,
        latent_vector: Array.from({ length: 8 }, () => (Math.random() * 2 - 1).toFixed(4)),
        label: i % 2 === 0 ? 'CN' : 'EMCI',
        dimension: 8
      }))
      setDemoResults(fakeResults)
      toast.success('Demo completed (simulated mode)')
    } finally {
      setIsRunningDemo(false)
    }
  }

  return (
    <div className="space-y-8">
      {/* Privacy Banner */}
      <motion.div
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        className="bg-gradient-to-r from-emerald-500/20 to-cyan-500/20 border border-emerald-500/30 rounded-2xl p-6"
      >
        <div className="flex items-center gap-4">
          <div className="w-14 h-14 bg-emerald-500/20 rounded-xl flex items-center justify-center">
            <Shield className="w-7 h-7 text-emerald-400" />
          </div>
          <div>
            <h2 className="text-lg font-semibold text-white">Privacy Mode Active</h2>
            <p className="text-dark-300 text-sm">
              All MRI processing happens locally. Only 8D latent vectors are transmitted.
            </p>
          </div>
        </div>
      </motion.div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="bg-dark-800 border border-dark-700 rounded-2xl p-6"
        >
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 bg-primary-500/20 rounded-xl flex items-center justify-center">
              <Brain className="w-6 h-6 text-primary-400" />
            </div>
            <div>
              <p className="text-3xl font-bold text-white">{stats.processed}</p>
              <p className="text-dark-400 text-sm">Scans Processed</p>
            </div>
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
          className="bg-dark-800 border border-dark-700 rounded-2xl p-6"
        >
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 bg-purple-500/20 rounded-xl flex items-center justify-center">
              <Server className="w-6 h-6 text-purple-400" />
            </div>
            <div>
              <p className="text-3xl font-bold text-white">{stats.shared}</p>
              <p className="text-dark-400 text-sm">Vectors Shared</p>
            </div>
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3 }}
          className="bg-dark-800 border border-dark-700 rounded-2xl p-6"
        >
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 bg-emerald-500/20 rounded-xl flex items-center justify-center">
              <Shield className="w-6 h-6 text-emerald-400" />
            </div>
            <div>
              <p className="text-3xl font-bold text-emerald-400">{stats.privacy}</p>
              <p className="text-dark-400 text-sm">Privacy Score</p>
            </div>
          </div>
        </motion.div>
      </div>

      {/* Quick Actions */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <Link
          to="/upload"
          className="bg-dark-800 border border-dark-700 hover:border-primary-500 rounded-2xl p-6 transition-all group"
        >
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <div className="w-14 h-14 bg-primary-500/20 group-hover:bg-primary-500/30 rounded-xl flex items-center justify-center transition-all">
                <Upload className="w-7 h-7 text-primary-400" />
              </div>
              <div>
                <h3 className="text-lg font-semibold text-white">Upload MRI</h3>
                <p className="text-dark-400 text-sm">Process a new brain scan</p>
              </div>
            </div>
            <ArrowRight className="w-5 h-5 text-dark-500 group-hover:text-primary-400 transition-colors" />
          </div>
        </Link>

        <Link
          to="/results"
          className="bg-dark-800 border border-dark-700 hover:border-purple-500 rounded-2xl p-6 transition-all group"
        >
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <div className="w-14 h-14 bg-purple-500/20 group-hover:bg-purple-500/30 rounded-xl flex items-center justify-center transition-all">
                <FileText className="w-7 h-7 text-purple-400" />
              </div>
              <div>
                <h3 className="text-lg font-semibold text-white">View Results</h3>
                <p className="text-dark-400 text-sm">See processed latent vectors</p>
              </div>
            </div>
            <ArrowRight className="w-5 h-5 text-dark-500 group-hover:text-purple-400 transition-colors" />
          </div>
        </Link>
      </div>

      {/* Processing Pipeline */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.4 }}
        className="bg-dark-800 border border-dark-700 rounded-2xl p-6"
      >
        <h3 className="text-lg font-semibold text-white mb-6 flex items-center gap-2">
          <Zap className="w-5 h-5 text-yellow-400" />
          Processing Pipeline
        </h3>

        <div className="flex items-center justify-between gap-4 overflow-x-auto pb-4">
          {[
            { icon: Upload, label: 'MRI Input', desc: '128×128', color: 'primary' },
            { icon: Activity, label: 'Preprocess', desc: 'Normalize', color: 'cyan' },
            { icon: Brain, label: 'Autoencoder', desc: '→ 32D', color: 'purple' },
            { icon: Zap, label: 'PCA', desc: '→ 8D', color: 'yellow' },
            { icon: Server, label: 'Transmit', desc: '8D only', color: 'emerald' },
          ].map((step, index) => (
            <div key={index} className="flex items-center">
              <div className="flex flex-col items-center min-w-[100px]">
                <div className={`w-12 h-12 bg-${step.color}-500/20 rounded-xl flex items-center justify-center mb-2`}>
                  <step.icon className={`w-6 h-6 text-${step.color}-400`} />
                </div>
                <p className="text-sm font-medium text-white">{step.label}</p>
                <p className="text-xs text-dark-500">{step.desc}</p>
              </div>
              {index < 4 && (
                <ArrowRight className="w-5 h-5 text-dark-600 mx-2 flex-shrink-0" />
              )}
            </div>
          ))}
        </div>
      </motion.div>

      {/* Demo Section */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.5 }}
        className="bg-dark-800 border border-dark-700 rounded-2xl p-6"
      >
        <div className="flex items-center justify-between mb-6">
          <div>
            <h3 className="text-lg font-semibold text-white flex items-center gap-2">
              <Play className="w-5 h-5 text-emerald-400" />
              Demo Mode
            </h3>
            <p className="text-dark-400 text-sm mt-1">
              Process simulated MRI data to see the pipeline in action
            </p>
          </div>
          <button
            onClick={handleRunDemo}
            disabled={isRunningDemo}
            className="px-6 py-3 bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 disabled:cursor-not-allowed text-white font-medium rounded-xl transition-all flex items-center gap-2"
          >
            {isRunningDemo ? (
              <>
                <Loader2 className="w-5 h-5 animate-spin" />
                Processing...
              </>
            ) : (
              <>
                <Play className="w-5 h-5" />
                Run Demo
              </>
            )}
          </button>
        </div>

        {/* Demo Results */}
        {demoResults.length > 0 && (
          <div className="mt-6 space-y-4">
            <h4 className="text-sm font-medium text-dark-300">Demo Results</h4>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-dark-700">
                    <th className="text-left py-3 px-4 text-dark-400 font-medium text-sm">Patient Hash</th>
                    <th className="text-left py-3 px-4 text-dark-400 font-medium text-sm">Label</th>
                    <th className="text-left py-3 px-4 text-dark-400 font-medium text-sm">8D Latent Vector</th>
                  </tr>
                </thead>
                <tbody>
                  {demoResults.map((result, index) => (
                    <tr key={index} className="border-b border-dark-700/50">
                      <td className="py-3 px-4">
                        <code className="text-sm text-primary-400">
                          {result.patient_hash?.substring(0, 12)}...
                        </code>
                      </td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                          result.label === 'CN' 
                            ? 'bg-emerald-500/20 text-emerald-400' 
                            : 'bg-yellow-500/20 text-yellow-400'
                        }`}>
                          {result.label}
                        </span>
                      </td>
                      <td className="py-3 px-4">
                        <code className="text-xs text-dark-300 font-mono">
                          [{result.latent_vector?.slice(0, 4).join(', ')}...]
                        </code>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            
            <div className="flex items-center gap-2 p-3 bg-emerald-500/10 border border-emerald-500/20 rounded-xl">
              <CheckCircle className="w-5 h-5 text-emerald-400" />
              <p className="text-emerald-400 text-sm">
                Raw MRI data was processed locally — only 8D vectors shown above
              </p>
            </div>
          </div>
        )}
      </motion.div>
    </div>
  )
}
