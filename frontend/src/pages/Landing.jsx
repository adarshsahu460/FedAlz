import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { 
  Brain, 
  Shield, 
  Lock, 
  Zap, 
  ArrowRight, 
  CheckCircle,
  Server,
  Database
} from 'lucide-react'

export default function Landing() {
  return (
    <div className="min-h-screen animated-gradient">
      {/* Navigation */}
      <nav className="px-8 py-6">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-gradient-to-br from-primary-500 to-purple-600 rounded-xl flex items-center justify-center">
              <Brain className="w-6 h-6 text-white" />
            </div>
            <span className="text-xl font-bold text-white">QuantumFed</span>
          </div>
          <div className="flex items-center gap-4">
            <Link
              to="/login"
              className="px-4 py-2 text-dark-300 hover:text-white transition-colors"
            >
              Login
            </Link>
            <Link
              to="/register"
              className="px-6 py-2 bg-primary-600 hover:bg-primary-700 text-white rounded-xl transition-colors"
            >
              Get Started
            </Link>
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <section className="px-8 py-20">
        <div className="max-w-7xl mx-auto text-center">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
          >
            <div className="inline-flex items-center gap-2 px-4 py-2 bg-primary-500/10 border border-primary-500/20 rounded-full mb-8">
              <Shield className="w-4 h-4 text-primary-400" />
              <span className="text-sm text-primary-300">Privacy-Preserving AI</span>
            </div>
            
            <h1 className="text-5xl md:text-7xl font-bold mb-6">
              <span className="text-white">Federated Learning for</span>
              <br />
              <span className="gradient-text">Medical Imaging</span>
            </h1>
            
            <p className="text-xl text-dark-300 max-w-2xl mx-auto mb-10">
              Process MRI scans locally. Share only privacy-preserving latent vectors. 
              Never expose raw patient data.
            </p>

            <div className="flex items-center justify-center gap-4">
              <Link
                to="/register"
                className="inline-flex items-center gap-2 px-8 py-4 bg-primary-600 hover:bg-primary-700 text-white font-medium rounded-xl transition-all btn-glow"
              >
                Start Processing
                <ArrowRight className="w-5 h-5" />
              </Link>
              <Link
                to="/login"
                className="inline-flex items-center gap-2 px-8 py-4 bg-dark-800 hover:bg-dark-700 text-white font-medium rounded-xl border border-dark-600 transition-all"
              >
                Hospital Login
              </Link>
            </div>
          </motion.div>
        </div>
      </section>

      {/* Pipeline Visualization */}
      <section className="px-8 py-16">
        <div className="max-w-5xl mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.2 }}
            className="bg-dark-800/50 backdrop-blur-xl border border-dark-700 rounded-2xl p-8"
          >
            <h2 className="text-2xl font-bold text-white text-center mb-8">
              How It Works
            </h2>
            
            <div className="flex items-center justify-between gap-4 overflow-x-auto pb-4">
              {/* Step 1 */}
              <div className="flex flex-col items-center min-w-[140px]">
                <div className="w-16 h-16 bg-primary-500/20 border border-primary-500/30 rounded-2xl flex items-center justify-center mb-3">
                  <Database className="w-8 h-8 text-primary-400" />
                </div>
                <p className="text-sm font-medium text-white">MRI Upload</p>
                <p className="text-xs text-dark-400">128×128 Image</p>
              </div>

              <ArrowRight className="w-6 h-6 text-dark-500 flex-shrink-0" />

              {/* Step 2 */}
              <div className="flex flex-col items-center min-w-[140px]">
                <div className="w-16 h-16 bg-purple-500/20 border border-purple-500/30 rounded-2xl flex items-center justify-center mb-3">
                  <Zap className="w-8 h-8 text-purple-400" />
                </div>
                <p className="text-sm font-medium text-white">Autoencoder</p>
                <p className="text-xs text-dark-400">32D Latent</p>
              </div>

              <ArrowRight className="w-6 h-6 text-dark-500 flex-shrink-0" />

              {/* Step 3 */}
              <div className="flex flex-col items-center min-w-[140px]">
                <div className="w-16 h-16 bg-cyan-500/20 border border-cyan-500/30 rounded-2xl flex items-center justify-center mb-3">
                  <Lock className="w-8 h-8 text-cyan-400" />
                </div>
                <p className="text-sm font-medium text-white">PCA Reduction</p>
                <p className="text-xs text-dark-400">8D Vector</p>
              </div>

              <ArrowRight className="w-6 h-6 text-dark-500 flex-shrink-0" />

              {/* Step 4 */}
              <div className="flex flex-col items-center min-w-[140px]">
                <div className="w-16 h-16 bg-emerald-500/20 border border-emerald-500/30 rounded-2xl flex items-center justify-center mb-3">
                  <Server className="w-8 h-8 text-emerald-400" />
                </div>
                <p className="text-sm font-medium text-white">Federated Server</p>
                <p className="text-xs text-dark-400">8D Only</p>
              </div>
            </div>

            <div className="mt-6 p-4 bg-emerald-500/10 border border-emerald-500/20 rounded-xl text-center">
              <p className="text-emerald-400 text-sm">
                <Shield className="w-4 h-4 inline mr-2" />
                Raw MRI data never leaves your hospital infrastructure
              </p>
            </div>
          </motion.div>
        </div>
      </section>

      {/* Features */}
      <section className="px-8 py-16">
        <div className="max-w-7xl mx-auto">
          <div className="grid md:grid-cols-3 gap-6">
            <motion.div
              initial={{ opacity: 0, y: 30 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: 0.3 }}
              className="bg-dark-800/50 backdrop-blur-xl border border-dark-700 rounded-2xl p-6"
            >
              <div className="w-12 h-12 bg-primary-500/20 rounded-xl flex items-center justify-center mb-4">
                <Lock className="w-6 h-6 text-primary-400" />
              </div>
              <h3 className="text-lg font-semibold text-white mb-2">Local Processing</h3>
              <p className="text-dark-400 text-sm">
                All sensitive MRI processing happens on your infrastructure. 
                Raw data stays within your hospital network.
              </p>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, y: 30 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: 0.4 }}
              className="bg-dark-800/50 backdrop-blur-xl border border-dark-700 rounded-2xl p-6"
            >
              <div className="w-12 h-12 bg-emerald-500/20 rounded-xl flex items-center justify-center mb-4">
                <Shield className="w-6 h-6 text-emerald-400" />
              </div>
              <h3 className="text-lg font-semibold text-white mb-2">8D Privacy Vector</h3>
              <p className="text-dark-400 text-sm">
                Only 8-dimensional latent representations are shared. 
                Reconstruction of original images is mathematically infeasible.
              </p>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, y: 30 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: 0.5 }}
              className="bg-dark-800/50 backdrop-blur-xl border border-dark-700 rounded-2xl p-6"
            >
              <div className="w-12 h-12 bg-purple-500/20 rounded-xl flex items-center justify-center mb-4">
                <Brain className="w-6 h-6 text-purple-400" />
              </div>
              <h3 className="text-lg font-semibold text-white mb-2">TensorFlow AI</h3>
              <p className="text-dark-400 text-sm">
                State-of-the-art CNN autoencoder with PCA dimensionality reduction 
                for optimal feature extraction.
              </p>
            </motion.div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="px-8 py-8 border-t border-dark-800">
        <div className="max-w-7xl mx-auto text-center">
          <p className="text-dark-500 text-sm">
            QuantumFed - Privacy-Preserving Federated Learning for Medical Imaging
          </p>
          <p className="text-dark-600 text-xs mt-2">
            Research prototype. Not for clinical use.
          </p>
        </div>
      </footer>
    </div>
  )
}
