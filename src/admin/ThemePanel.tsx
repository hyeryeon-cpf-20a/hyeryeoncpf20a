import { PALETTE } from '../lib/defaults'
import { SANS_FONTS, SCRIPT_FONTS, SERIF_FONTS } from '../lib/fonts'
import { formatKoFull, parseWedding } from '../lib/date'
import { useRef, useState } from 'react'
import { deleteMusic, uploadMusic } from '../lib/api'
import { mediaUrl } from '../lib/image'
import { useEditor } from './EditorContext'
import { Btn, ColorInput, Field, Group, Segmented, Select, Slider, TextInput, Toggle } from './ui'

const COLOR_LABELS: Record<keyof typeof PALETTE, string> = {
  bg: '메인 배경',
  bg2: '보조 배경',
  text: '글자색',
  accent: '포인트 (샴페인 골드)',
  sage: '보조 포인트 (세이지)',
  wax: '포인트 2 (로즈 브라운)',
  muted: '보조 글자색',
}

const PRESETS: { name: string; colors: typeof PALETTE }[] = [
  { name: 'Warm Ivory (기본)', colors: PALETTE },
  { name: 'Sage Garden', colors: { bg: '#F9FAF6', bg2: '#EEF1E8', text: '#4C5048', accent: '#A9A27F', sage: '#BCC6B2', wax: '#7E8F72', muted: '#959A8E' } },
  { name: 'Rosy Morning', colors: { bg: '#FBF8F6', bg2: '#F5ECE8', text: '#5A4A47', accent: '#C2A28E', sage: '#C9CDBF', wax: '#B07673', muted: '#A1918C' } },
  { name: 'Linen Grey', colors: { bg: '#F8F7F4', bg2: '#EFEDE8', text: '#4A4744', accent: '#A89F92', sage: '#B9BFB5', wax: '#8C7A70', muted: '#98938C' } },
]

/** 디자인 테마: 색·봉투·장식을 한 번에 바꾸는 묶음 */
const DESIGN_THEMES = [
  {
    id: 'ivory',
    name: 'Warm Ivory',
    desc: '아이보리 · 샴페인 골드 · 실링왁스',
    swatch: ['#FAF9F6', '#B8A489', '#A86B69'],
    colors: PALETTE,
    envelope: { envStyle: 'classic' as const, envelopeColor: '#F7F3EC', liningColor: '#EFE8DC', texture: 'cotton' as const, outlineColor: '', closure: 'seal' as const, waxColor: PALETTE.wax },
    highlight: PALETTE.wax,
  },
  {
    id: 'pearl',
    name: '진주',
    desc: '블랙 · 화이트 · 진주펄',
    swatch: ['#FFFFFF', '#151515', '#E9E5DF'],
    colors: { bg: '#FFFFFF', bg2: '#F6F5F2', text: '#151515', accent: '#A39D95', sage: '#E7E3DD', wax: '#CFC9C1', muted: '#8E8984' },
    envelope: {
      envStyle: 'pearl' as const,
      envelopeColor: '#F8F7F4',
      liningColor: '#EFECE7',
      texture: 'cotton' as const,
      outlineColor: '',
      closure: 'seal' as const,
      pearlClosure: 'seal' as const,
      waxColor: '#ECE9E4',
      waxEmblem: 'shell' as const,
    },
    highlight: '#151515',
  },
]

export function ThemePanel() {
  const { draft, update } = useEditor()
  const t = draft.theme
  const p = parseWedding(draft.wedding)
  return (
    <div>
      <div className="sticky top-0 z-10 border-b border-stone-100 bg-white/95 px-5 pb-3 pt-4 backdrop-blur">
        <p className="text-[11px] text-stone-400">모든 페이지에 적용</p>
        <p className="text-[15px] font-semibold text-stone-800">기본 정보 · 전체 디자인</p>
      </div>

      <Group title="디자인 테마">
        <div className="grid grid-cols-2 gap-2">
          {DESIGN_THEMES.map((t) => {
            const on = t.colors.bg.toUpperCase() === draft.theme.colors.bg.toUpperCase() && t.colors.text.toUpperCase() === draft.theme.colors.text.toUpperCase()
            return (
              <button
                key={t.id}
                type="button"
                onClick={() =>
                  update((d) => {
                    d.theme.colors = { ...t.colors }
                    d.sections.forEach((sec) => {
                      if (sec.type === 'envelope') Object.assign(sec.settings, t.envelope)
                      if (sec.type === 'calendar') sec.settings.highlightColor = t.highlight
                    })
                  })
                }
                className={`rounded-xl border p-3 text-left transition ${on ? 'border-[#8a7a66] bg-[#F4F0E8]' : 'border-stone-200 hover:bg-stone-50'}`}
              >
                <span className="flex -space-x-1">
                  {t.swatch.map((c) => (
                    <span key={c} className="h-5 w-5 rounded-full border border-stone-300" style={{ background: c }} />
                  ))}
                </span>
                <span className="mt-2 block text-[13px] font-semibold text-stone-800">{t.name}</span>
                <span className="block text-[11px] text-stone-500">{t.desc}</span>
              </button>
            )
          })}
        </div>
        <p className="text-[11px] text-stone-400">색상, 봉투 모양, 실링왁스·진주, 달력 강조색이 한 번에 바뀌어요. 아래에서 하나씩 더 바꿀 수 있어요.</p>
      </Group>

      <Group title="결혼식 일시">
        <div className="grid grid-cols-2 gap-2">
          <Field label="날짜">
            <input
              type="date"
              className="w-full rounded-lg border border-stone-200 px-3 py-2 text-[13px]"
              value={draft.wedding.date}
              onChange={(e) => e.target.value && update((d) => void (d.wedding.date = e.target.value))}
            />
          </Field>
          <Field label="시간">
            <input
              type="time"
              className="w-full rounded-lg border border-stone-200 px-3 py-2 text-[13px]"
              value={draft.wedding.time}
              onChange={(e) => e.target.value && update((d) => void (d.wedding.time = e.target.value))}
            />
          </Field>
        </div>
        <p className="text-[12px] text-stone-500">→ {formatKoFull(p)} (한국 시간 기준)</p>
        <p className="text-[11px] text-stone-400">달력, D-day, 메인 날짜, 마지막 인사가 이 값으로 자동 계산돼요.</p>
      </Group>

      <Group title="신랑 · 신부 이름">
        <div className="grid grid-cols-2 gap-2">
          <TextInput label="신랑 (한글)" value={draft.couple.groomKo} onChange={(v) => update((d) => void (d.couple.groomKo = v))} />
          <TextInput label="신부 (한글)" value={draft.couple.brideKo} onChange={(v) => update((d) => void (d.couple.brideKo = v))} />
          <TextInput label="신랑 (영문)" value={draft.couple.groomEn} onChange={(v) => update((d) => void (d.couple.groomEn = v))} />
          <TextInput label="신부 (영문)" value={draft.couple.brideEn} onChange={(v) => update((d) => void (d.couple.brideEn = v))} />
        </div>
      </Group>

      <Group title="색상">
        <div className="flex flex-wrap gap-1.5">
          {PRESETS.map((pr) => (
            <button
              key={pr.name}
              type="button"
              onClick={() => update((d) => void (d.theme.colors = { ...pr.colors }))}
              className="flex items-center gap-1.5 rounded-full border border-stone-200 px-2.5 py-1 text-[11.5px] text-stone-600 hover:bg-stone-50"
            >
              <span className="flex -space-x-1">
                {[pr.colors.bg2, pr.colors.accent, pr.colors.wax].map((c) => (
                  <span key={c} className="h-3 w-3 rounded-full border border-white" style={{ background: c }} />
                ))}
              </span>
              {pr.name}
            </button>
          ))}
        </div>
        {(Object.keys(COLOR_LABELS) as (keyof typeof PALETTE)[]).map((k) => (
          <ColorInput key={k} label={COLOR_LABELS[k]} value={t.colors[k]} onChange={(v) => update((d) => void (d.theme.colors[k] = v))} />
        ))}
      </Group>

      <Group title="폰트">
        <Select label="영문 필기체 (이름 · Thank you)" value={t.fonts.script} onChange={(v) => update((d) => void (d.theme.fonts.script = v))} options={SCRIPT_FONTS.map((f) => ({ value: f.family, label: f.label }))} />
        <Select label="영문 세리프 (제목 · 날짜)" value={t.fonts.serif} onChange={(v) => update((d) => void (d.theme.fonts.serif = v))} options={SERIF_FONTS.map((f) => ({ value: f.family, label: f.label }))} />
        <Select label="한글 본문" value={t.fonts.sans} onChange={(v) => update((d) => void (d.theme.fonts.sans = v))} options={SANS_FONTS.map((f) => ({ value: f.family, label: f.label }))} />
        <Slider label="기본 글자 크기" min={13} max={18} step={0.5} value={t.baseFontSize} onChange={(v) => update((d) => void (d.theme.baseFontSize = v))} format={(n) => `${n}px`} />
        <Slider label="자간" min={-0.03} max={0.08} step={0.005} value={t.letterSpacing} onChange={(v) => update((d) => void (d.theme.letterSpacing = v))} format={(n) => `${n.toFixed(3)}em`} />
      </Group>

      <MusicGroup />

      <Group title="페이지 내비게이션">
        <Toggle label="세로 내비게이션 표시" checked={draft.nav.enabled} onChange={(v) => update((d) => void (d.nav.enabled = v))} />
        <Segmented
          label="위치"
          value={draft.nav.position}
          onChange={(v) => update((d) => void (d.nav.position = v))}
          options={[
            { value: 'left', label: '왼쪽' },
            { value: 'right', label: '오른쪽' },
          ]}
        />
        <Toggle label="현재 페이지 이름 항상 표시" checked={draft.nav.showLabels} onChange={(v) => update((d) => void (d.nav.showLabels = v))} hint="끄면 점을 눌렀을 때만 잠깐 표시돼요. 이름은 왼쪽 목록에서 더블클릭해 바꿀 수 있어요." />
      </Group>

      <Group title="전체 애니메이션">
        <Toggle label="애니메이션 사용" checked={draft.animation.enabled} onChange={(v) => update((d) => void (d.animation.enabled = v))} hint="하객 기기의 ‘동작 줄이기’ 설정은 항상 존중돼요." />
        <Slider label="전체 속도" min={0.5} max={2} step={0.1} value={draft.animation.speed} onChange={(v) => update((d) => void (d.animation.speed = v))} format={(n) => `×${n}`} />
        <Btn onClick={() => update((d) => d.sections.forEach((s) => (s.style.animation.enabled = true)))}>모든 페이지 애니메이션 켜기</Btn>
      </Group>
    </div>
  )
}

function MusicGroup() {
  const { draft, update, invitationId, toast } = useEditor()
  const m = draft.music
  const input = useRef<HTMLInputElement>(null)
  const [busy, setBusy] = useState(false)
  async function onFile(f: File | undefined) {
    if (!f) return
    setBusy(true)
    try {
      const file = await uploadMusic(invitationId, f)
      const old = m.file?.path
      update((d) => {
        d.music.file = file
        d.music.enabled = true
      })
      if (old) void deleteMusic(old).catch(() => {})
      toast('음악을 올렸어요. 게시하면 하객 화면에 적용돼요.')
    } catch (e) {
      toast((e as Error).message, 'error')
    } finally {
      setBusy(false)
      if (input.current) input.current.value = ''
    }
  }
  return (
    <Group title="배경음악">
      <input ref={input} type="file" accept="audio/mpeg,audio/mp4,audio/x-m4a,audio/aac,.mp3,.m4a,.aac" className="hidden" onChange={(e) => void onFile(e.target.files?.[0])} />
      {m.file ? (
        <div className="space-y-2 rounded-lg border border-stone-200 p-3">
          <p className="truncate text-[12.5px] text-stone-700">♪ {m.file.name}</p>
          <audio controls preload="none" src={mediaUrl(m.file.path)} className="h-9 w-full" />
          <div className="flex gap-2">
            <Btn onClick={() => input.current?.click()} disabled={busy}>
              {busy ? '올리는 중…' : '다른 곡으로 바꾸기'}
            </Btn>
            <Btn
              variant="danger"
              disabled={busy}
              onClick={() => {
                const old = m.file?.path
                update((d) => {
                  d.music.file = null
                  d.music.enabled = false
                })
                if (old) void deleteMusic(old).catch(() => {})
              }}
            >
              삭제
            </Btn>
          </div>
        </div>
      ) : (
        <Btn onClick={() => input.current?.click()} disabled={busy}>
          {busy ? '올리는 중…' : '음악 파일 올리기 (mp3 · m4a)'}
        </Btn>
      )}
      <Toggle label="배경음악 사용" checked={m.enabled && !!m.file} onChange={(v) => update((d) => void (d.music.enabled = v))} />
      <Toggle
        label="봉투를 열면 자동 재생"
        checked={m.autoplay}
        onChange={(v) => update((d) => void (d.music.autoplay = v))}
        hint="휴대폰은 화면을 누르기 전에는 소리를 낼 수 없어서, 하객이 봉투를 탭하는 순간 재생돼요. 끄면 음표 버튼을 눌러야 재생돼요."
      />
      <Slider label="볼륨" min={0.1} max={1} step={0.05} value={m.volume} onChange={(v) => update((d) => void (d.music.volume = v))} format={(n) => `${Math.round(n * 100)}%`} />
      <Segmented
        label="음표 버튼 위치"
        value={m.position}
        onChange={(v) => update((d) => void (d.music.position = v))}
        options={[
          { value: 'right', label: '오른쪽 위' },
          { value: 'left', label: '왼쪽 위' },
        ]}
      />
      <p className="text-[11px] text-stone-400">곡은 끝나면 처음부터 반복돼요. 아이폰이 무음 모드면 소리가 나지 않아요. 관리자 미리보기에서는 자동 재생되지 않아요.</p>
    </Group>
  )
}
