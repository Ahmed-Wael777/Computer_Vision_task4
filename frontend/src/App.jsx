import { useState, useCallback } from 'react'
import TabSwitcher    from './components/TabSwitcher'
import ImageUploader  from './components/ImageUploader'
import MethodSelector from './components/MethodSelector'
import ResultViewer   from './components/ResultViewer'
import { applyThreshold, applySegment } from './api/processingApi'

export default function App() {
  const [activeTab,    setActiveTab]    = useState('threshold')
  const [imageFile,    setImageFile]    = useState(null)
  const [originalSrc,  setOriginalSrc]  = useState(null)
  const [method,       setMethod]       = useState('otsu')
  const [k,            setK]            = useState(4)
  const [loading,      setLoading]      = useState(false)
  const [result,       setResult]       = useState(null)   // full API response
  const [error,        setError]        = useState(null)

  /* Reset result when tab or method changes */
  const handleTabChange = (tab) => {
    setActiveTab(tab)
    setMethod(tab === 'threshold' ? 'otsu' : 'kmeans')
    setResult(null)
    setError(null)
  }

  const handleImageSelect = useCallback((file) => {
    setImageFile(file)
    setOriginalSrc(URL.createObjectURL(file))
    setResult(null)
    setError(null)
  }, [])

  const handleProcess = async () => {
    if (!imageFile) { setError('Please upload an image first.'); return }
    setLoading(true)
    setError(null)
    setResult(null)
    try {
      let data
      if (activeTab === 'threshold') {
        data = await applyThreshold(imageFile, method)
      } else {
        data = await applySegment(imageFile, method, k)
      }
      setResult(data)
    } catch (err) {
      const msg =
        err?.response?.data?.error ||
        err?.response?.data?.detail ||
        err?.message ||
        'An unexpected error occurred.'
      setError(msg)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-surface-900 text-slate-100 flex flex-col">
      {/* ── Header ─────────────────────────────────────────────────────────── */}
      <header className="border-b border-surface-700 bg-surface-800/60 backdrop-blur-md sticky top-0 z-20">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-accent-400 to-accent-600 flex items-center justify-center text-lg shadow-lg shadow-accent-600/40">
              🔬
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight leading-none">Image Processing Toolkit</h1>
              <p className="text-xs text-slate-400 mt-0.5">Thresholding &amp; Segmentation • NumPy from scratch</p>
            </div>
          </div>
          <span className="hidden sm:block text-xs text-slate-500 border border-surface-600 rounded-full px-3 py-1">
            CV Task 4
          </span>
        </div>
      </header>

      {/* ── Main layout ────────────────────────────────────────────────────── */}
      <main className="flex-1 max-w-7xl mx-auto w-full px-4 sm:px-6 py-8">
        {/* Tab switcher */}
        <div className="mb-6">
          <TabSwitcher activeTab={activeTab} onTabChange={handleTabChange} />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-[340px,1fr] gap-6">
          {/* ── LEFT PANEL ─────────────────────────────────────────────────── */}
          <aside className="flex flex-col gap-5">
            {/* Upload */}
            <section className="glass p-5 flex flex-col gap-4">
              <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider">Upload Image</h2>
              <ImageUploader onImageSelect={handleImageSelect} />
            </section>

            {/* Method selector */}
            <section className="glass p-5">
              <MethodSelector
                tab={activeTab}
                selectedMethod={method}
                onSelect={setMethod}
                k={k}
                onKChange={setK}
              />
            </section>

            {/* Process button */}
            <button
              id="process-btn"
              onClick={handleProcess}
              disabled={loading || !imageFile}
              className="btn-primary flex items-center justify-center gap-2 w-full py-3 text-base"
            >
              {loading ? (
                <>
                  <span className="spinner" />
                  Processing…
                </>
              ) : (
                <>⚡ Process Image</>
              )}
            </button>

            {/* Error */}
            {error && (
              <div
                id="error-message"
                className="rounded-xl bg-danger/10 border border-danger/40 px-4 py-3 text-sm text-red-400 fade-in"
              >
                ⚠️ {error}
              </div>
            )}
          </aside>

          {/* ── RIGHT PANEL ────────────────────────────────────────────────── */}
          <section className="glass p-6 min-h-[400px]">
            <ResultViewer
              originalSrc={originalSrc}
              resultB64={result?.result_image}
              processingTimeMs={result?.processing_time_ms}
              method={result?.method}
              extraInfo={result?.extra_info}
              loading={loading}
            />
          </section>
        </div>
      </main>

      {/* ── Footer ─────────────────────────────────────────────────────────── */}
      <footer className="border-t border-surface-700 py-4 text-center text-xs text-slate-600">
        Image Processing Toolkit • Django REST + Vite React • Algorithms implemented with NumPy
      </footer>
    </div>
  )
}
