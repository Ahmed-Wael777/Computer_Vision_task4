import axios from 'axios'

const BASE = '/api'

/**
 * POST to /api/threshold/
 * @param {File}   imageFile   - uploaded image file
 * @param {string} method      - 'optimal' | 'otsu' | 'spectral' | 'local'
 */
export async function applyThreshold(imageFile, method) {
  const form = new FormData()
  form.append('image', imageFile)
  form.append('method', method)
  const { data } = await axios.post(`${BASE}/threshold/`, form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

/**
 * POST to /api/segment/
 * @param {File}   imageFile   - uploaded image file
 * @param {string} method      - 'kmeans' | 'region_growing' | 'agglomerative' | 'mean_shift'
 * @param {number} [k=4]       - number of clusters (for kmeans / agglomerative)
 */
export async function applySegment(imageFile, method, k = 4) {
  const form = new FormData()
  form.append('image', imageFile)
  form.append('method', method)
  form.append('k', String(k))
  const { data } = await axios.post(`${BASE}/segment/`, form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}
