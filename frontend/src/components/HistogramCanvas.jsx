import { useEffect, useRef } from 'react'

export default function HistogramCanvas({ histogram, isColor = false, rHist, gHist, bHist }) {
  const canvasRef = useRef(null)

  useEffect(() => {
    if (!histogram || !canvasRef.current) return

    const canvas = canvasRef.current

    // ── Fix 1: sync internal resolution to actual CSS size ──
    const rect = canvas.getBoundingClientRect()
    canvas.width  = rect.width  || 600
    canvas.height = rect.height || 160

    const ctx  = canvas.getContext('2d')
    const W    = canvas.width
    const H    = canvas.height
    const padL = 44, padB = 28, padT = 12, padR = 12
    const plotW = W - padL - padR
    const plotH = H - padT - padB

    ctx.clearRect(0, 0, W, H)
    ctx.fillStyle = '#13161e'
    ctx.fillRect(0, 0, W, H)

    // ── Fix 2: exclude bin-0 (background) from max so brain tissue is visible ──
    const getMax = (data) => {
      // ignore bin 0 (background) and bin 255 (watermark) for scaling
      const interior = data.slice(1, 255)
      return Math.max(...interior, 1)
    }

    const draw = (data, color) => {
      const max  = getMax(data)
      const barW = plotW / 256
      ctx.fillStyle = color
      for (let i = 0; i < 256; i++) {
        // cap bar height at plotH so bin-0 spike doesn't overflow
        const barH = Math.min((data[i] / max) * plotH, plotH)
        ctx.fillRect(
          padL + i * barW,
          padT + plotH - barH,
          Math.max(1, barW - 0.3),
          barH
        )
      }
    }

    if (isColor && rHist && gHist && bHist) {
      ctx.globalAlpha = 0.55
      draw(rHist, '#ef4444')
      draw(gHist, '#22c55e')
      draw(bHist, '#3b82f6')
      ctx.globalAlpha = 1.0
    } else {
      draw(histogram, '#818cf8')
    }

    // ── Axes ──
    ctx.strokeStyle = '#374151'
    ctx.lineWidth   = 1
    ctx.beginPath()
    ctx.moveTo(padL, padT)
    ctx.lineTo(padL, padT + plotH)
    ctx.lineTo(padL + plotW, padT + plotH)
    ctx.stroke()

    // ── X-axis labels ──
    ctx.fillStyle = '#6b7280'
    ctx.font      = '10px Inter, sans-serif'
    ctx.textAlign = 'center'
    for (const v of [0, 64, 128, 192, 255]) {
      const x = padL + (v / 255) * plotW
      ctx.fillText(v, x, H - 6)
      ctx.strokeStyle = '#1f2937'
      ctx.lineWidth   = 1
      ctx.beginPath()
      ctx.moveTo(x, padT + plotH)
      ctx.lineTo(x, padT + plotH + 3)
      ctx.stroke()
    }

    // ── Y-axis label ──
    ctx.save()
    ctx.translate(12, padT + plotH / 2)
    ctx.rotate(-Math.PI / 2)
    ctx.fillStyle = '#6b7280'
    ctx.font      = '10px Inter, sans-serif'
    ctx.textAlign = 'center'
    ctx.fillText('Count', 0, 0)
    ctx.restore()

    // ── Threshold line (draw a vertical line at bin 128 as reference) ──
    ctx.strokeStyle = '#f59e0b'
    ctx.lineWidth   = 1
    ctx.setLineDash([3, 3])
    ctx.beginPath()
    const midX = padL + (128 / 255) * plotW
    ctx.moveTo(midX, padT)
    ctx.lineTo(midX, padT + plotH)
    ctx.stroke()
    ctx.setLineDash([])

  }, [histogram, isColor, rHist, gHist, bHist])

  return (
    <div className="flex flex-col gap-1">
      <div className="flex items-center justify-between">
        <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
          Histogram
        </p>
        {isColor && (
          <div className="flex gap-2 text-xs">
            <span className="text-red-400">■ R</span>
            <span className="text-green-400">■ G</span>
            <span className="text-blue-400">■ B</span>
          </div>
        )}
      </div>

      {/* Fix 3: let CSS control size, canvas syncs internally */}
      <canvas
        ref={canvasRef}
        className="w-full rounded-xl"
        style={{ height: '160px', display: 'block' }}
      />
    </div>
  )
}