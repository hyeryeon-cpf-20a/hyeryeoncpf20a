// Supabase 무료 플랜은 일주일 동안 요청이 없으면 프로젝트를 일시정지합니다.
// Vercel 크론이 하루에 한 번 이 주소를 불러 가벼운 조회를 보내서 멈추지 않게 합니다.
export default async function handler(req, res) {
  const url = process.env.VITE_SUPABASE_URL
  const key = process.env.VITE_SUPABASE_PUBLISHABLE_KEY || process.env.VITE_SUPABASE_ANON_KEY
  const slug = process.env.VITE_DEFAULT_SLUG || 'our-wedding'
  if (!url || !key) {
    res.status(500).json({ ok: false, error: 'Supabase env vars missing' })
    return
  }
  try {
    const r = await fetch(`${url}/rest/v1/rpc/get_public_invitation`, {
      method: 'POST',
      headers: { apikey: key, Authorization: `Bearer ${key}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ p_slug: slug }),
    })
    res.setHeader('Cache-Control', 'no-store')
    res.status(r.ok ? 200 : 502).json({ ok: r.ok, status: r.status, at: new Date().toISOString() })
  } catch (e) {
    res.status(502).json({ ok: false, error: String(e) })
  }
}
