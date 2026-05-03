import HistogramCanvas from './HistogramCanvas'

/**
 * ResultViewer — side-by-side original vs result + histogram + metadata.
 * Props:
 *   originalSrc       : string  (object URL of uploaded file)
 *   resultB64         : string  (base64 PNG from backend)
 *   processingTimeMs  : number
 *   method            : string
 *   extraInfo         : object  { threshold_value, num_segments, histogram }
 *   loading           : boolean
 */
export default function ResultViewer({
  originalSrc,
  resultB64,
  processingTimeMs,
  method,
  extraInfo,
  loading,
}) {
  const resultSrc = resultB64 ? `data:image/png;base64,${resultB64}` : null

  const handleDownload = () => {
    if (!resultSrc) return
    const a = document.createElement('a')
    a.href = resultSrc
    a.download = `result_${method}.png`
    a.click()
  }

  return (
    <div className="flex flex-col gap-5 fade-in">
      {/* Images side-by-side */}
      <div className="grid grid-cols-2 gap-4">
        {/* Original */}
        <div className="flex flex-col gap-2">
          <span className="label-badge self-start">Original</span>
          {originalSrc ? (
            <img
              id="original-image"
              src={originalSrc}
              alt="Original"
              className="w-full h-48 object-contain rounded-xl bg-surface-800 border border-surface-600"
            />
          ) : (
            <div className="w-full h-48 rounded-xl bg-surface-800 border border-surface-600 flex items-center justify-center text-slate-500 text-sm">
              No image yet
            </div>
          )}
        </div>

        {/* Result */}
        <div className="flex flex-col gap-2">
          <span className="label-badge self-start">Result</span>
          {loading ? (
            <div className="w-full h-48 rounded-xl skeleton flex items-center justify-center">
              <div className="spinner" />
            </div>
          ) : resultSrc ? (
            <img
              id="result-image"
              src={resultSrc}
              alt="Result"
              className="w-full h-48 object-contain rounded-xl bg-surface-800 border border-accent-500/30"
            />
          ) : (
            <div className="w-full h-48 rounded-xl bg-surface-800 border border-dashed border-surface-600 flex items-center justify-center text-slate-500 text-sm">
              Process an image
            </div>
          )}
        </div>
      </div>

      {/* Metadata row */}
      {!loading && resultSrc && (
        <div className="flex flex-wrap items-center gap-3">
          {processingTimeMs != null && (
            <span className="label-badge text-warn">⏱ {processingTimeMs} ms</span>
          )}
          {method && (
            <span className="label-badge capitalize">{method.replace('_', ' ')}</span>
          )}
          {extraInfo?.threshold_value != null && (
            <span className="label-badge">T = {extraInfo.threshold_value}</span>
          )}
          {extraInfo?.num_segments != null && (
            <span className="label-badge">Segments: {extraInfo.num_segments}</span>
          )}
          <button
            id="download-btn"
            onClick={handleDownload}
            className="ml-auto btn-primary text-xs px-4 py-2"
          >
            ⬇ Download PNG
          </button>
        </div>
      )}

      {/* Loading skeleton metadata */}
      {loading && (
        <div className="flex gap-3">
          <div className="skeleton h-6 w-24 rounded-full" />
          <div className="skeleton h-6 w-20 rounded-full" />
        </div>
      )}

      {/* Histogram */}
      {(extraInfo?.histogram || loading) && (
        <div className="glass p-4">
          {loading ? (
            <div className="skeleton h-36 w-full rounded-xl" />
          ) : (
            <HistogramCanvas histogram={extraInfo.histogram} isColor={false} />
          )}
        </div>
      )}
    </div>
  )
}
