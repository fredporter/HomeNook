/**
 * TV Guide store — Live TV channels + EPG schedule.
 * Wired to:
 *   GET /api/tv/guide → fetchGuide
 */
import { defineStore } from 'pinia'
import { ref } from 'vue'

export interface TVChannel {
  id: string
  name: string
  number: string
  image_url?: string | null
  channel_type: string
}

export interface TVProgramme {
  id: string
  title: string
  start_time: string
  end_time: string
  time: string
  overview: string
  is_live: boolean
  channel_id: string
}

const API = 'http://localhost:7890'

function formatClock(value: string) {
  if (!value) return ''
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
}

export const useTVStore = defineStore('tv', () => {
  const channels = ref<TVChannel[]>([])
  const schedules = ref<Record<string, TVProgramme[]>>({})
  const loading = ref(false)
  const liveOnline = ref(false)

  async function fetchGuide() {
    loading.value = true
    try {
      const res = await fetch(`${API}/api/tv/guide`)
      const data = await res.json()
      channels.value = (data.channels || []).map((ch: Record<string, string>) => ({
        id: ch.id || ch.Id || '',
        name: ch.name || ch.Name || '',
        number: ch.number || ch.Number || '',
        image_url: ch.image_url || null,
        channel_type: ch.channel_type || 'tv',
      }))
      const rawSchedules = data.schedules || {}
      const mapped: Record<string, TVProgramme[]> = {}
      for (const [channelId, programmes] of Object.entries(rawSchedules)) {
        mapped[channelId] = ((programmes as Record<string, string>[]) || []).map((prog) => ({
          id: prog.id || prog.Id || '',
          title: prog.title || prog.Name || '',
          start_time: prog.start_time || prog.StartDate || '',
          end_time: prog.end_time || prog.EndDate || '',
          time: prog.time || formatClock(prog.start_time || prog.StartDate || ''),
          overview: prog.overview || prog.Overview || '',
          is_live: Boolean((prog as { is_live?: boolean }).is_live),
          channel_id: prog.channel_id || prog.ChannelId || channelId,
        }))
      }
      schedules.value = mapped
      liveOnline.value = data.jellyfin_online || false
    } catch (e) {
      console.warn('TV guide fetch failed:', e)
    } finally {
      loading.value = false
    }
  }

  function getProgrammesForChannel(channelId: string): TVProgramme[] {
    return schedules.value[channelId] || []
  }

  return {
    channels, schedules, loading, liveOnline,
    fetchGuide, getProgrammesForChannel,
  }
})