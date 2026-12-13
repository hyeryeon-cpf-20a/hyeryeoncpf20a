import { useEffect, useRef, useState } from 'react'
import { mediaUrl } from '../lib/image'
import { useInvite } from './context'

/**
 * 배경음악. 휴대폰은 화면을 누르기 전에는 소리를 낼 수 없어서,
 * 하객이 처음 화면을 누를 때(보통 봉투를 열 때) 재생을 시작합니다.
 * 화면 위쪽의 작은 버튼으로 끄고 켤 수 있어요.
 */
export function MusicPlayer({ visible }: { visible: boolean }) {
  const { content, flags } = useInvite()
  const m = content.music
  const src = m.file?.path ? mediaUrl(m.file.path) : ''
  const audio = useRef<HTMLAudioElement>(null)
  const [playing, setPlaying] = useState(false)
  const fade = useRef<number | undefined>(undefined)
  const resumeOnShow = useRef(false)
  const vol = Math.min(1, Math.max(0.05, m.volume || 0.6))

  function start() {
    const a = audio.current
    if (!a) return Promise.resolve(false)
    a.volume = 0
    return a
      .play()
      .then(() => {
        setPlaying(true)
        window.clearInterval(fade.current)
        fade.current = window.setInterval(() => {
          a.volume = Math.min(vol, a.volume + vol / 20)
          if (a.volume >= vol) window.clearInterval(fade.current)
        }, 80)
        return true
      })
      .catch(() => false)
  }
  function stop() {
    window.clearInterval(fade.current)
    audio.current?.pause()
    setPlaying(false)
  }

  // 처음 화면을 누를 때 자동 재생 (관리자 미리보기에서는 하지 않음)
  useEffect(() => {
    if (!src || !m.autoplay || flags.preview) return
    const events = ['pointerup', 'touchend', 'click', 'keydown'] as const
    let done = false
    const off = () => events.forEach((e) => window.removeEventListener(e, onFirst, true))
    function onFirst(e: Event) {
      if (done) return
      if ((e.target as HTMLElement | null)?.closest?.('[data-music-btn]')) {
        done = true
        off()
        return
      }
      void start().then((ok) => {
        if (ok) {
          done = true
          off()
        }
      })
    }
    events.forEach((e) => window.addEventListener(e, onFirst, true))
    return off
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [src, m.autoplay, flags.preview])

  // 다른 앱으로 가면 멈추고, 돌아오면 다시 재생
  useEffect(() => {
    const fn = () => {
      const a = audio.current
      if (!a) return
      if (document.hidden) {
        resumeOnShow.current = !a.paused
        if (!a.paused) a.pause()
      } else if (resumeOnShow.current) {
        resumeOnShow.current = false
        void a.play().catch(() => setPlaying(false))
      }
    }
    document.addEventListener('visibilitychange', fn)
    return () => document.removeEventListener('visibilitychange', fn)
  }, [])

  useEffect(() => {
    if (audio.current && playing) audio.current.volume = vol
  }, [vol, playing])
  useEffect(() => () => window.clearInterval(fade.current), [])

  if (!src) return null
  return (
    <>
      <audio ref={audio} src={src} loop preload="auto" playsInline />
      <button
        type="button"
        data-music-btn
        aria-label={playing ? '배경음악 끄기' : '배경음악 켜기'}
        onClick={() => (playing ? stop() : void start())}
        className="fixed z-50 flex h-9 w-9 items-center justify-center rounded-full transition-opacity duration-500"
        style={{
          top: 'calc(env(safe-area-inset-top, 0px) + 12px)',
          [m.position === 'left' ? 'left' : 'right']: 12,
          opacity: visible ? 1 : 0,
          pointerEvents: visible ? 'auto' : 'none',
          background: 'color-mix(in srgb, var(--c-bg) 78%, transparent)',
          border: '1px solid color-mix(in srgb, var(--c-text) 14%, transparent)',
          color: 'var(--c-text)',
          boxShadow: '0 2px 10px rgba(0,0,0,.08)',
        }}
      >
        {playing ? (
          <span className="flex h-3.5 items-end gap-[2.5px]" aria-hidden="true">
            {[0, 1, 2].map((i) => (
              <span key={i} className="music-bar w-[2.5px] rounded-full" style={{ background: 'currentColor', animationDelay: `${i * 0.18}s` }} />
            ))}
          </span>
        ) : (
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" aria-hidden="true">
            <path d="M9 18V6l10-2v12" />
            <circle cx="6.5" cy="18" r="2.5" />
            <circle cx="16.5" cy="16" r="2.5" />
            <path d="M3 3l18 18" opacity=".7" />
          </svg>
        )}
      </button>
    </>
  )
}
