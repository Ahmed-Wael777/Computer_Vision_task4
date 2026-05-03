import { useCallback, useRef, useState } from 'react'

/**
 * ImageUploader — drag-and-drop + click-to-browse zone.
 * Shows preview, dimensions, and file size after selection.
 * Props:
 *   onImageSelect : (file: File) => void
 */
export default function ImageUploader({ onImageSelect }) {
  const [preview, setPreview] = useState(null)
  const [info, setInfo]       = useState(null)
  const [dragging, setDragging] = useState(false)
  const inputRef = useRef(null)

  const handleFile = useCallback((file) => {
    if (!file) return
    const allowed = ['image/jpeg', 'image/png', 'image/bmp']
    if (!allowed.includes(file.type)) {
      alert('Please upload a JPG, PNG, or BMP image.')
      return
    }
    const url = URL.createObjectURL(file)
    const img = new Image()
    img.onload = () => {
      setInfo({ w: img.naturalWidth, h: img.naturalHeight, size: file.size })
      URL.revokeObjectURL(url)
    }
    img.src = url
    setPreview(URL.createObjectURL(file))
    onImageSelect(file)
  }, [onImageSelect])

  const onInputChange = (e) => handleFile(e.target.files[0])
  const onDrop = (e) => {
    e.preventDefault()
    setDragging(false)
    handleFile(e.dataTransfer.files[0])
  }
  const onDragOver  = (e) => { e.preventDefault(); setDragging(true) }
  const onDragLeave = ()  => setDragging(false)

  const formatBytes = (b) =>
    b < 1024 ? `${b} B` : b < 1048576 ? `${(b / 1024).toFixed(1)} KB` : `${(b / 1048576).toFixed(1)} MB`

  return (
    <div className="flex flex-col gap-3">
      <div
        id="drop-zone"
        role="button"
        tabIndex={0}
        onClick={() => inputRef.current?.click()}
        onKeyDown={(e) => e.key === 'Enter' && inputRef.current?.click()}
        onDrop={onDrop}
        onDragOver={onDragOver}
        onDragLeave={onDragLeave}
        className={`relative flex flex-col items-center justify-center gap-2 rounded-2xl border-2 border-dashed
          cursor-pointer transition-all duration-200 min-h-[160px] p-4 text-center
          ${dragging
            ? 'border-accent-400 bg-accent-500/10 scale-[1.01]'
            : 'border-surface-600 hover:border-accent-500/60 hover:bg-surface-700/50'
          }`}
      >
        {preview ? (
          <img
            src={preview}
            alt="uploaded preview"
            className="max-h-36 max-w-full object-contain rounded-xl shadow-lg"
          />
        ) : (
          <>
            <div className="text-4xl">🖼️</div>
            <p className="text-slate-300 text-sm font-medium">
              Drag & drop or <span className="text-accent-400 underline">browse</span>
            </p>
            <p className="text-slate-500 text-xs">JPG, PNG, BMP</p>
          </>
        )}
        <input
          ref={inputRef}
          id="file-input"
          type="file"
          accept=".jpg,.jpeg,.png,.bmp"
          className="hidden"
          onChange={onInputChange}
        />
      </div>

      {info && (
        <div className="flex gap-2 flex-wrap">
          <span className="label-badge">{info.w} × {info.h} px</span>
          <span className="label-badge">{formatBytes(info.size)}</span>
        </div>
      )}
    </div>
  )
}
