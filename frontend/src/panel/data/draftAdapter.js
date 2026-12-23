import { PALETTE } from './bookingsModel.js'

export function cfgFromDraft(d) {
  const model = d.bookingModel
  const cfg = {
    model,
    items: (d.services?.map((s) => s.name) ?? d.items).map((name, i) => ({
      name,
      color: PALETTE[i % PALETTE.length],
      cap: d.pricing?.[name]?.cap ?? d.capacity?.caps?.[name] ?? 10,
      deposit: d.pricing?.[name]?.free === false,
      on: d.meta?.[name]?.on !== false,
      days: model === 'capacity' ? null : d.meta?.[name]?.days ?? null,
      autoConfirm: !d.meta?.[name]?.needsApproval,
    })),
    timed: d.timed ?? null,
    capacity: d.capacity ?? null,
    range: d.range ?? null,
  }
  cfg.deposit = cfg.items.some((i) => i.deposit)
  return cfg
}

export function tableKind(cfg) {
  if (cfg.model === 'capacity') return 'capacity'
  if (cfg.model === 'timed') return cfg.timed.mode === 'fixed' ? 'timed-fixed' : 'timed-duration'
  return null
}
