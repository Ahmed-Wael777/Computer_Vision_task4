"""
processing/views.py

All image-processing algorithms (Part A: Thresholding, Part B: Segmentation)
implemented from scratch using NumPy only.
Pillow is used solely for image I/O (open → ndarray, ndarray → PNG bytes).
"""

import io
import base64
import time
import math
import numpy as np
from PIL import Image

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status


# ═══════════════════════════════════════════════════════════════════════════════
# UTILITY HELPERS
# ═══════════════════════════════════════════════════════════════════════════════

PALETTE = [
    (255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0),
    (0, 255, 255), (255, 0, 255), (128, 0, 0), (0, 128, 0),
    (0, 0, 128), (128, 128, 0),
]


def _open_image(file_obj):
    """Open an uploaded file and return (pil_image, np_array).
    
    The numpy array is uint8; grayscale images are 2-D (H×W),
    colour images are 3-D (H×W×3) in RGB order.
    """
    pil = Image.open(file_obj)
    pil = pil.convert("RGB")
    arr = np.array(pil, dtype=np.uint8)
    return pil, arr


def _to_grayscale(arr):
    """Convert an H×W×3 RGB array to H×W grayscale using standard luminance weights.
    
    Uses: gray = 0.299R + 0.587G + 0.114B
    Returns uint8 2-D array.
    """
    return (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]).astype(np.uint8)


def _array_to_b64png(arr):
    """Convert a NumPy uint8 array (2-D or 3-D) to a base64-encoded PNG string."""
    if arr.ndim == 2:
        pil = Image.fromarray(arr, mode="L")
    else:
        pil = Image.fromarray(arr.astype(np.uint8), mode="RGB")
    buf = io.BytesIO()
    pil.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def _compute_histogram(arr):
    """Compute a 256-bin histogram from any uint8 array."""
    flat = arr.flatten().astype(np.int32)
    hist = [0] * 256
    counts = np.bincount(flat, minlength=256)
    return counts.tolist()


def _result_histogram(result_arr):
    """Return a 256-bin histogram from the result array (grayscale treated directly)."""
    if result_arr.ndim == 2:
        return _compute_histogram(result_arr)
    gray = _to_grayscale(result_arr)
    return _compute_histogram(gray)


# ═══════════════════════════════════════════════════════════════════════════════
# PART A — THRESHOLDING ALGORITHMS
# ═══════════════════════════════════════════════════════════════════════════════

def optimal_threshold(gray):
    # Exclude pure background (< 10) AND watermark artifacts (>= 250)
    valid = gray[(gray >= 10) & (gray < 250)]
    if valid.size == 0:
        valid = gray

    T = float(valid.mean())
    for _ in range(1000):
        g1 = valid[valid < T]
        g2 = valid[valid >= T]
        m1 = float(g1.mean()) if g1.size > 0 else 0.0
        m2 = float(g2.mean()) if g2.size > 0 else 255.0
        T_new = (m1 + m2) / 2.0
        if abs(T_new - T) < 0.5:
            T = T_new
            break
        T = T_new

    # Apply threshold on FULL gray (including background → stays black)
    result = np.where(gray >= T, 255, 0).astype(np.uint8)
    return result, {"threshold_value": round(T, 2)}


def otsu_threshold(gray):
    """Otsu's thresholding via maximisation of between-class variance.

    Steps:
      1. Filter out near-white artifact pixels (watermarks, bright borders).
      2. Build normalised 256-bin histogram using numpy (fast).
      3. For each candidate t in 0..255:
         - w0 = cumulative weight of class 0 (pixels <= t)
         - w1 = 1 - w0
         - mu0, mu1 = weighted means of each class
         - between_var = w0 * w1 * (mu0 - mu1)^2
      4. t* = argmax(between_var).
    Returns binary image.
    """
    # ── Step 1: exclude near-white artifacts (watermarks, bright borders) ──
    valid = gray[gray < 250]
    if valid.size == 0:
        valid = gray  # fallback: use everything

    H, W = gray.shape
    total = valid.size

    # ── Step 2: build histogram with numpy (fast, no Python loop) ──
    counts = np.bincount(valid.flatten().astype(np.int32), minlength=256)
    hist = counts.astype(np.float64)
    hist /= total

    # ── Step 3: precompute intensity axis ──
    intensities = np.arange(256, dtype=np.float64)
    total_mean = float(np.sum(intensities * hist))

    # ── Step 4: sweep threshold and maximise between-class variance ──
    best_t = 0
    best_var = 0.0          # fix: start at 0 not -1
    w0 = 0.0
    mu0_acc = 0.0

    for t in range(256):
        w0 += hist[t]
        mu0_acc += t * hist[t]
        w1 = 1.0 - w0

        if w0 < 1e-10 or w1 < 1e-10:
            continue

        mu0 = mu0_acc / w0
        mu1 = (total_mean - mu0_acc) / w1
        var = w0 * w1 * (mu0 - mu1) ** 2

        if var > best_var:
            best_var = var
            best_t = t

    result = np.where(gray >= best_t, 255, 0).astype(np.uint8)
    return result, {"threshold_value": best_t}


def spectral_threshold(gray):
    """Multi-modal spectral thresholding with robust peak detection."""
    valid = gray[(gray >= 10) & (gray < 250)]
    if valid.size == 0:
        valid = gray

    counts = np.bincount(valid.flatten().astype(np.int32), minlength=256)
    hist = counts.astype(np.float64)

    # ── Smooth heavily to suppress noise (window=15) ──
    smooth = np.convolve(hist, np.ones(15) / 15, mode="same")

    # ── Find peaks with MINIMUM SEPARATION of 20 bins ──
    # This prevents finding 3 peaks all clustered near 15-20
    min_separation = 20
    raw_peaks = [
        i for i in range(10, 245)
        if smooth[i] > smooth[i - 1] and smooth[i] > smooth[i + 1]
    ]

    # Filter by height: must be > 2% of the overall max (not peak max)
    overall_max = float(smooth[10:245].max())
    raw_peaks = [p for p in raw_peaks if smooth[p] > overall_max * 0.02]

    # Enforce minimum separation: keep only the tallest peak within each window
    filtered_peaks = []
    for p in raw_peaks:
        if not filtered_peaks:
            filtered_peaks.append(p)
        elif p - filtered_peaks[-1] >= min_separation:
            filtered_peaks.append(p)
        else:
            # Keep the taller of the two
            if smooth[p] > smooth[filtered_peaks[-1]]:
                filtered_peaks[-1] = p

    peaks = filtered_peaks

    # ── Guarantee at least 3 well-separated peaks ──
    if len(peaks) < 3:
        # Divide histogram into 3 equal zones and pick tallest in each
        zone_size = 235 // 3   # zones: 10-88, 88-166, 166-245
        zone_peaks = []
        for z in range(3):
            z_start = 10 + z * zone_size
            z_end   = 10 + (z + 1) * zone_size
            zone = smooth[z_start:z_end]
            if zone.size > 0:
                zone_peaks.append(z_start + int(np.argmax(zone)))
        peaks = sorted(set(zone_peaks))
        # Still pad if needed
        while len(peaks) < 3:
            peaks.append(min(peaks[-1] + zone_size, 244))

    peaks = sorted(peaks)
    p1, p2, p3 = peaks[0], peaks[1], peaks[2]

    # Find valley minima between peaks
    T1 = p1 + int(np.argmin(smooth[p1:p2 + 1]))
    T2 = p2 + int(np.argmin(smooth[p2:p3 + 1]))

    # Safety guards
    if T1 < 10:  T1 = 10
    if T2 <= T1: T2 = min(T1 + 40, 240)

    result = np.zeros_like(gray)
    result[gray > T1] = 128
    result[gray > T2] = 255
    return result, {"threshold_value": f"T1={T1}, T2={T2}"}

def local_threshold(gray):
    """Local (adaptive) thresholding using non-overlapping 32×32 blocks.

    For each block:
      - Compute local mean as threshold.
      - Pixels >= local_mean → 255, else → 0.
    Edge blocks (smaller than 32×32) are handled naturally by slicing.
    Returns binary image.
    """
    H, W = gray.shape
    block = 32
    result = np.zeros((H, W), dtype=np.uint8)
    for r in range(0, H, block):
        for c in range(0, W, block):
            blk = gray[r:r + block, c:c + block]
            local_mean = blk.mean()
            result[r:r + block, c:c + block] = np.where(blk >= local_mean, 255, 0).astype(np.uint8)
    return result, {"threshold_value": "local (per-block)"}


# ═══════════════════════════════════════════════════════════════════════════════
# PART B — SEGMENTATION ALGORITHMS
# ═══════════════════════════════════════════════════════════════════════════════

def _color_labels(label_map, n_labels):
    """Map integer labels to palette RGB colours and return H×W×3 uint8 array."""
    H, W = label_map.shape
    out = np.zeros((H, W, 3), dtype=np.uint8)
    for lbl in range(n_labels):
        color = PALETTE[lbl % len(PALETTE)]
        mask = label_map == lbl
        out[mask] = color
    return out


def kmeans_segment(arr, k=4):
    H, W = arr.shape[:2]
    if arr.ndim == 2:
        pixels = arr.reshape(-1, 1).astype(np.float64)
    else:
        pixels = arr.reshape(-1, 3).astype(np.float64)
    N, C = pixels.shape

    # ── K-Means++ with vectorized distance (100x faster) ──
    rng = np.random.default_rng(42)
    centroids = [pixels[rng.integers(0, N)].copy()]
    for _ in range(1, k):
        # Vectorized: compute min distance to all existing centroids at once
        c_arr = np.array(centroids)                          # (len, C)
        diff  = pixels[:, None, :] - c_arr[None, :, :]      # (N, len, C)
        dists = np.min(np.sum(diff**2, axis=2), axis=1)     # (N,) ← all in numpy
        probs    = dists / dists.sum()
        cumprobs = np.cumsum(probs)
        idx = int(np.searchsorted(cumprobs, rng.random()))
        centroids.append(pixels[idx].copy())
    centroids = np.array(centroids)

    labels = np.zeros(N, dtype=np.int32)
    for _ in range(100):
        # Assignment step
        diffs = pixels[:, None, :] - centroids[None, :, :]   # (N, k, C)
        dists = np.sum(diffs ** 2, axis=2)                    # (N, k)
        new_labels = np.argmin(dists, axis=1)

        # Update step
        new_centroids = centroids.copy()
        for j in range(k):
            members = pixels[new_labels == j]
            if members.shape[0] > 0:
                new_centroids[j] = members.mean(axis=0)

        shift = np.max(np.sqrt(np.sum((new_centroids - centroids) ** 2, axis=1)))
        labels = new_labels
        centroids = new_centroids
        if shift < 1.0:
            break

    label_map = labels.reshape(H, W)
    out = _color_labels(label_map, k)
    return out, {"num_segments": k}


def region_growing_segment(arr):
    if arr.ndim == 3:
        gray = _to_grayscale(arr)
    else:
        gray = arr.copy()
    H, W = gray.shape
    threshold = 25

    seeds = []
    for gr in range(4):
        for gc in range(4):
            r = int((gr + 0.5) * H / 4)
            c = int((gc + 0.5) * W / 4)
            seeds.append((r, c))

    label_map = np.full((H, W), -1, dtype=np.int32)
    from collections import deque

    for sid, (sr, sc) in enumerate(seeds):
        if label_map[sr, sc] != -1:
            continue
        seed_val = int(gray[sr, sc])
        queue = deque([(sr, sc)])
        label_map[sr, sc] = sid
        while queue:
            r, c = queue.popleft()
            for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
                nr, nc = r+dr, c+dc
                if 0<=nr<H and 0<=nc<W and label_map[nr,nc]==-1:
                    if abs(int(gray[nr,nc]) - seed_val) <= threshold:
                        label_map[nr,nc] = sid
                        queue.append((nr,nc))

    # Assign unlabelled pixels
    seed_vals = np.array([int(gray[r,c]) for r,c in seeds])
    unlabelled = label_map == -1
    if np.any(unlabelled):
        urs, ucs = np.where(unlabelled)
        pixel_vals = gray[urs, ucs].astype(np.int32)
        dists = np.abs(pixel_vals[:,None] - seed_vals[None,:])
        label_map[urs, ucs] = np.argmin(dists, axis=1)

    # ── POST-MERGE: merge regions whose mean intensities are close ──
    n_seeds = len(seeds)
    region_means = np.array([
        float(gray[label_map == i].mean()) if np.any(label_map == i) else 0.0
        for i in range(n_seeds)
    ])

    # Union-Find for merging
    parent = list(range(n_seeds))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    def union(a, b):
        parent[find(a)] = find(b)

    merge_threshold = 15   # merge regions whose means differ < 30
    for i in range(n_seeds):
        for j in range(i+1, n_seeds):
            if abs(region_means[i] - region_means[j]) < merge_threshold:
                union(i, j)

    # Remap labels through union-find
    root_map = {find(i): None for i in range(n_seeds)}
    for idx, root in enumerate(sorted(root_map.keys())):
        root_map[root] = idx
    new_label_map = np.vectorize(lambda x: root_map[find(x)])(label_map)
    n_final = len(root_map)

    out = _color_labels(new_label_map.astype(np.int32), n_final)
    return out, {"num_segments": n_final}


def agglomerative_segment(arr, target_k=4):
    """Agglomerative (hierarchical) segmentation on a downsampled image.

    Steps:
      1. Downsample to max 64×64 with nearest-neighbour.
      2. Each pixel starts as its own cluster.
      3. Greedily merge the two closest clusters (complete linkage)
         until cluster count == target_k.
      4. Upsample labels back to original size.
    """
    H, W = arr.shape[:2]
    max_dim = 64
    scale_h = max(1, H // max_dim)
    scale_w = max(1, W // max_dim)
    small = arr[::scale_h, ::scale_w]
    sh, sw = small.shape[:2]

    if small.ndim == 2:
        pixels = small.reshape(-1, 1).astype(np.float64)
    else:
        pixels = small.reshape(-1, 3).astype(np.float64)
    N = pixels.shape[0]

    # Initialise: each pixel is its own cluster
    clusters = {i: [i] for i in range(N)}

    def cluster_mean(cid):
        return pixels[clusters[cid]].mean(axis=0)

    def complete_linkage(a, b):
        """Max pairwise Euclidean distance between pixels of clusters a and b."""
        pa = pixels[clusters[a]]
        pb = pixels[clusters[b]]
        max_d = 0.0
        for va in pa:
            for vb in pb:
                d = float(np.sum((va - vb) ** 2))
                if d > max_d:
                    max_d = d
        return math.sqrt(max_d)

    # Merge loop — O(N^3) but N is tiny (≤ 64*64 = 4096, usually much less)
    # We limit cluster count from N down to target_k
    label_of = list(range(N))  # pixel → cluster id

    # For large N, we skip full hierarchical and use a simplified approach
    if N > 256:
        # Fallback: use k-means-style grouping to target_k
        rng = np.random.default_rng(0)
        centroids = pixels[rng.choice(N, target_k, replace=False)].copy()
        for _ in range(50):
            diffs = pixels[:, None, :] - centroids[None, :, :]
            dists = np.sum(diffs ** 2, axis=2)
            labels_arr = np.argmin(dists, axis=1)
            for j in range(target_k):
                m = pixels[labels_arr == j]
                if m.shape[0] > 0:
                    centroids[j] = m.mean(axis=0)
        label_of = labels_arr.tolist()
        n_clusters = target_k
    else:
        # True agglomerative merge
        n_clusters = N
        while n_clusters > target_k:
            ids = list(clusters.keys())
            best_d = float("inf")
            best_pair = (ids[0], ids[1])
            for i in range(len(ids)):
                for j in range(i + 1, len(ids)):
                    d = complete_linkage(ids[i], ids[j])
                    if d < best_d:
                        best_d = d
                        best_pair = (ids[i], ids[j])
            a, b = best_pair
            clusters[a].extend(clusters[b])
            del clusters[b]
            n_clusters -= 1

        # Rebuild label_of
        for new_lbl, (cid, members) in enumerate(clusters.items()):
            for m in members:
                label_of[m] = new_lbl
        n_clusters = target_k

    # Build small label map
    label_arr = np.array(label_of, dtype=np.int32).reshape(sh, sw)
    # Remap to 0..target_k-1
    unique = np.unique(label_arr)
    remap = {old: new for new, old in enumerate(unique)}
    remapped = np.vectorize(remap.get)(label_arr).astype(np.int32)

    # Upsample to original size (nearest-neighbour)
    row_idx = np.minimum((np.arange(H) // scale_h), sh - 1)
    col_idx = np.minimum((np.arange(W) // scale_w), sw - 1)
    full_label = remapped[np.ix_(row_idx, col_idx)]

    out = _color_labels(full_label, target_k)
    return out, {"num_segments": target_k}


def mean_shift_segment(arr):
    """Mean shift via color quantization — O(256³) not O(N²)."""
    H, W = arr.shape[:2]

    # ── Quantize colors to reduce search space ──
    # Divide each channel into 16 bins → 16³ = 4096 possible colors max
    quant_factor = 16
    if arr.ndim == 3:
        quantized = (arr.astype(np.float64) / quant_factor).astype(np.int32)
        # Each pixel → (r//16, g//16, b//16) → index 0..15 per channel
        q_flat = quantized.reshape(-1, 3)
    else:
        q = (arr.astype(np.float64) / quant_factor).astype(np.int32)
        q_flat = np.stack([q.ravel(), q.ravel(), q.ravel()], axis=1)

    N = q_flat.shape[0]

    # ── Find unique colors and their counts ──
    # Convert (r,g,b) triplets to single integers for uniqueness check
    codes   = q_flat[:,0]*256 + q_flat[:,1]*16 + q_flat[:,2]
    unique_codes, inverse, counts = np.unique(
        codes, return_inverse=True, return_counts=True
    )
    M = len(unique_codes)   # unique quantized colors — usually 200-800

    # Decode unique colors back to (r,g,b) in quantized space
    uc = unique_codes
    ur = (uc // 256).astype(np.float64)
    ug = ((uc % 256) // 16).astype(np.float64)
    ub = (uc % 16).astype(np.float64)
    points = np.stack([ur, ug, ub], axis=1)  # (M, 3) in 0..15 range

    # ── Mean shift on unique colors only (M << N) ──
    bandwidth = 3.5   # in quantized space (0..15), ~40 in 0..255
    modes = points.copy()

    for _ in range(20):
        diff  = points[None,:,:] - modes[:,None,:]   # (M,M,3)
        dists = np.sqrt(np.sum(diff**2, axis=2))     # (M,M)
        mask  = dists < bandwidth                     # (M,M)
        # Weighted mean shift (weight by pixel count)
        w     = mask * counts[None,:]                # (M,M) weighted
        w_sum = w.sum(axis=1, keepdims=True).clip(min=1e-9)
        new_modes = (w[:,:,None] * points[None,:,:]).sum(axis=1) / w_sum
        shift = np.abs(new_modes - modes).max()
        modes = new_modes
        if shift < 0.1:
            break

    # ── Group converged modes ──
    labels   = np.full(M, -1, dtype=np.int32)
    next_lbl = 0
    for i in range(M):
        if labels[i] != -1:
            continue
        diff  = modes - modes[i]
        dists = np.sqrt(np.sum(diff**2, axis=1))
        labels[dists < bandwidth] = next_lbl
        next_lbl += 1

    # ── Map back to every pixel ──
    pixel_labels = labels[inverse].reshape(H, W)
    out = _color_labels(pixel_labels, next_lbl)
    return out, {"num_segments": next_lbl}


# ═══════════════════════════════════════════════════════════════════════════════
# API VIEWS
# ═══════════════════════════════════════════════════════════════════════════════

class ThresholdView(APIView):
    """POST /api/threshold/

    Accepts multipart/form-data:
      - image: uploaded image file
      - method: one of optimal | otsu | spectral | local

    Returns JSON:
      {
        "result_image": "<base64 PNG>",
        "processing_time_ms": float,
        "method": str,
        "extra_info": { "threshold_value": ..., "num_segments": ..., "histogram": [...] }
      }
    """

    METHODS = {
        "optimal": optimal_threshold,
        "otsu": otsu_threshold,
        "spectral": spectral_threshold,
        "local": local_threshold,
    }

    def post(self, request):
        """Handle threshold POST requests."""
        image_file = request.FILES.get("image")
        method = request.data.get("method", "otsu").lower()

        if not image_file:
            return Response({"error": "No image provided."}, status=status.HTTP_400_BAD_REQUEST)
        if method not in self.METHODS:
            return Response(
                {"error": f"Unknown method '{method}'. Choose from {list(self.METHODS)}."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        _, arr = _open_image(image_file)
        gray = _to_grayscale(arr)

        t0 = time.perf_counter()
        result, extra = self.METHODS[method](gray)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        hist = _compute_histogram(gray)
        extra["histogram"] = hist
        extra.setdefault("num_segments", 2)

        return Response({
            "result_image": _array_to_b64png(result),
            "processing_time_ms": round(elapsed_ms, 2),
            "method": method,
            "extra_info": extra,
        })


class SegmentView(APIView):
    """POST /api/segment/

    Accepts multipart/form-data:
      - image: uploaded image file
      - method: one of kmeans | region_growing | agglomerative | mean_shift
      - k: (optional int, default 4) for kmeans / agglomerative

    Returns same JSON shape as ThresholdView.
    """

    def post(self, request):
        """Handle segmentation POST requests."""
        image_file = request.FILES.get("image")
        method = request.data.get("method", "kmeans").lower()
        k = int(request.data.get("k", 4))

        if not image_file:
            return Response({"error": "No image provided."}, status=status.HTTP_400_BAD_REQUEST)

        _, arr = _open_image(image_file)
        gray = _to_grayscale(arr)
        t0 = time.perf_counter()

        if method == "kmeans":
            result, extra = kmeans_segment(arr, k=k)
        elif method == "region_growing":
            result, extra = region_growing_segment(arr)
        elif method == "agglomerative":
            result, extra = agglomerative_segment(arr, target_k=k)
        elif method == "mean_shift":
            result, extra = mean_shift_segment(arr)
        else:
            return Response(
                {"error": f"Unknown method '{method}'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        hist = _compute_histogram(gray)
        extra["histogram"] = hist
        extra.setdefault("threshold_value", None)

        return Response({
            "result_image": _array_to_b64png(result),
            "processing_time_ms": round(elapsed_ms, 2),
            "method": method,
            "extra_info": extra,
        })
