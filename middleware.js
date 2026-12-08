// Vercel Routing Middleware
// 기본 주소(/)는 정적 index.html이 그대로 나가서 카카오톡 미리보기에 기본 봉투 이미지가 떴습니다.
// 링크 미리보기를 읽어 가는 봇(카카오톡·페이스북·문자 등)에게만 /api/invite 로 돌려
// 청첩장 사진·제목이 들어간 미리보기를 주고, 사람(브라우저)의 요청은 손대지 않습니다.

const PREVIEW_BOTS =
  /kakaotalk-scrap|kakaostory|facebookexternalhit|facebot|twitterbot|slackbot|discordbot|telegrambot|linkedinbot|whatsapp|line\/|yeti|daumoa|applebot|bingpreview|skypeuripreview|pinterest|embedly|vkshare|redditbot/i

export const config = { matcher: ['/', '/index.html'] }

export default function middleware(request) {
  const ua = request.headers.get('user-agent') || ''
  if (!PREVIEW_BOTS.test(ua)) return // 사람: 그대로 진행
  const url = new URL('/api/invite', request.url)
  return new Response(null, { headers: { 'x-middleware-rewrite': url.toString() } })
}
