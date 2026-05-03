/**
 * MethodSelector — renders method buttons for the active tab.
 * Props:
 *   tab            : 'threshold' | 'segment'
 *   selectedMethod : string
 *   onSelect       : (method: string) => void
 *   k              : number  (for kmeans/agglomerative)
 *   onKChange      : (k: number) => void
 */

const THRESHOLD_METHODS = [
  { id: 'optimal',  label: 'Optimal',       icon: '🎯' },
  { id: 'otsu',     label: "Otsu's",         icon: '📊' },
  { id: 'spectral', label: 'Spectral',       icon: '🌈' },
  { id: 'local',    label: 'Local Adaptive', icon: '🔲' },
]

const SEGMENT_METHODS = [
  { id: 'kmeans',         label: 'K-Means',       icon: '🔵' },
  { id: 'region_growing', label: 'Region Growing', icon: '🌱' },
  { id: 'agglomerative',  label: 'Agglomerative',  icon: '🌲' },
  { id: 'mean_shift',     label: 'Mean Shift',     icon: '💫' },
]

export default function MethodSelector({ tab, selectedMethod, onSelect, k, onKChange }) {
  const methods = tab === 'threshold' ? THRESHOLD_METHODS : SEGMENT_METHODS
  const showK   = tab === 'segment' && (selectedMethod === 'kmeans' || selectedMethod === 'agglomerative')

  return (
    <div className="flex flex-col gap-3">
      <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Algorithm</p>
      <div className="grid grid-cols-2 gap-2">
        {methods.map(({ id, label, icon }) => (
          <button
            key={id}
            id={`method-${id}`}
            onClick={() => onSelect(id)}
            className={`btn-method text-left flex items-center gap-2 bg-surface-800 ${
              selectedMethod === id ? 'active' : ''
            }`}
          >
            <span className="text-base">{icon}</span>
            <span>{label}</span>
          </button>
        ))}
      </div>

      {showK && (
        <div className="flex items-center gap-3 mt-1">
          <label htmlFor="k-input" className="text-xs text-slate-400 font-medium whitespace-nowrap">
            Clusters (k)
          </label>
          <input
            id="k-input"
            type="number"
            min={2}
            max={10}
            value={k}
            onChange={(e) => onKChange(Number(e.target.value))}
            className="w-20 bg-surface-700 border border-surface-600 rounded-lg px-3 py-1.5
                       text-sm text-white focus:outline-none focus:border-accent-500 transition-colors"
          />
        </div>
      )}
    </div>
  )
}
