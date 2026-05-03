/**
 * TabSwitcher — renders two tabs: Thresholding and Segmentation.
 * Props:
 *   activeTab   : 'threshold' | 'segment'
 *   onTabChange : (tab) => void
 */
export default function TabSwitcher({ activeTab, onTabChange }) {
  const tabs = [
    { id: 'threshold', label: '⬛ Thresholding' },
    { id: 'segment',   label: '🎨 Segmentation' },
  ]
  return (
    <div className="flex gap-2 p-1 bg-surface-800 rounded-2xl">
      {tabs.map(({ id, label }) => (
        <button
          key={id}
          id={`tab-${id}`}
          onClick={() => onTabChange(id)}
          className={`tab flex-1 ${activeTab === id ? 'active' : 'inactive'}`}
        >
          {label}
        </button>
      ))}
    </div>
  )
}
