<script setup>
import { computed, reactive } from 'vue'
import { useRouter } from 'vue-router'
import SetupFrame from '../../components/business/setup/SetupFrame.vue'
import ScheduleEmpty from '../../components/business/schedule/ScheduleEmpty.vue'
import JalaliDateField from '../../components/business/schedule/JalaliDateField.vue'
import { draft, pruneSchedule } from '../../stores/setupDraft.js'
import { UNITS, FIELDS, defaults, problem } from '../../data/scheduleRules.js'
import '../../components/business/schedule/schedule.css'

const router = useRouter()
const picked = reactive({})

pruneSchedule()

const rows = computed(() =>
  draft.items.map((name) => ({
    name,
    units: UNITS.filter((u) => (draft.range.units[name] ?? []).includes(u.id)),
  })),
)

for (const r of rows.value) {
  draft.range.rules[r.name] ??= {}
  for (const u of r.units) draft.range.rules[r.name][u.id] ??= defaults(u.id)
}

const fa = (n) => Number(n).toLocaleString('fa-IR')
const rule = (name, id) => draft.range.rules[name][id]
const activeOf = (r) => (r.units.some((u) => u.id === picked[r.name]) ? picked[r.name] : r.units[0]?.id)
const issueOf = (r, u) => problem(u.id, rule(r.name, u.id))
const badCount = (r) => r.units.filter((u) => issueOf(r, u)).length
const locked = (u, it, f) => u === 'day' && !it.multi && (f.k === 'min' || f.k === 'max')

function choose(name, id, f, v) {
  const it = rule(name, id)
  it[f.k] = v
  if (id === 'day' && f.k === 'multi' && !v) {
    it.min = 1
    it.max = 1
  }
}
function typed(it, k, raw) {
  it[k] = raw === '' ? null : Number(raw)
}
function bump(it, k, d) {
  it[k] = Math.max(1, (it[k] || 0) + d)
}
const firstIssue = computed(() => {
  for (const r of rows.value) {
    if (!r.units.length) return `${r.name}: نوع رزرو انتخاب نشده.`
    for (const u of r.units) {
      const e = issueOf(r, u)
      if (e) return `${r.name} (${u.label}): ${e}.`
    }
  }
  return ''
})
const ready = computed(() => rows.value.length > 0 && !firstIssue.value)
</script>

<template>
  <SetupFrame
    :current="3"
    title="قوانین هر نوع رزرو"
    sub="برای هر مورد، قوانین هر نوعی که انتخاب کردید را در تب جدا تنظیم کنید."
  >
    <div class="sc-head">
      <h2>قوانین رزرو</h2>
      <span>هر مورد، هر نوع</span>
    </div>

    <ScheduleEmpty v-if="!draft.items.length" />

    <template v-else>
      <div class="sc-items">
        <div v-for="(r, i) in rows" :key="r.name" class="sc-item" :class="{ bad: badCount(r) || !r.units.length }">
          <div class="sc-ih">
            <span class="sc-num">{{ fa(i + 1) }}</span>
            <b>{{ r.name }}</b>
            <em :class="{ warn: badCount(r) || !r.units.length }">
              {{ !r.units.length ? 'نوعی انتخاب نشده' : badCount(r) ? `${fa(badCount(r))} نوع ناقص` : 'کامل' }}
            </em>
          </div>

          <div class="sc-chips" role="tablist">
            <button
              v-for="u in r.units" :key="u.id" type="button" role="tab"
              class="sc-chip tab" :class="{ on: activeOf(r) === u.id, bad: issueOf(r, u) }" :aria-selected="activeOf(r) === u.id"
              @click="picked[r.name] = u.id"
            >{{ u.label }}</button>
          </div>

          <div v-for="u in r.units" v-show="activeOf(r) === u.id" :key="u.id" class="sc-fg" role="tabpanel">
            <template v-for="f in FIELDS[u.id]" :key="f.k">
              <div v-if="f.t === 'seg'" class="sc-fld" :class="{ full: f.full }">
                <span class="sc-fl">{{ f.l }}</span>
                <div class="sc-chips" role="radiogroup">
                  <button
                    v-for="[val, text] in f.o" :key="val" type="button" role="radio"
                    class="sc-chip" :class="{ on: rule(r.name, u.id)[f.k] === val }" :aria-checked="rule(r.name, u.id)[f.k] === val"
                    @click="choose(r.name, u.id, f, val)"
                  >{{ text }}</button>
                </div>
              </div>

              <div v-else-if="f.t === 'num'" class="sc-fld">
                <span class="sc-fl">{{ f.l }}<small v-if="f.o">اختیاری</small></span>
                <div class="sc-nm" :class="{ dis: locked(u.id, rule(r.name, u.id), f) }">
                  <button type="button" aria-label="بیشتر" :disabled="locked(u.id, rule(r.name, u.id), f)" @click="bump(rule(r.name, u.id), f.k, 1)">+</button>
                  <input
                    type="number" inputmode="numeric" min="1" dir="ltr" :placeholder="f.o ? '—' : ''"
                    :disabled="locked(u.id, rule(r.name, u.id), f)"
                    :value="locked(u.id, rule(r.name, u.id), f) ? 1 : rule(r.name, u.id)[f.k] ?? ''"
                    @input="typed(rule(r.name, u.id), f.k, $event.target.value)"
                  />
                  <button type="button" aria-label="کمتر" :disabled="locked(u.id, rule(r.name, u.id), f)" @click="bump(rule(r.name, u.id), f.k, -1)">−</button>
                </div>
              </div>

              <JalaliDateField
                v-else-if="f.t === 'date'" v-model="rule(r.name, u.id)[f.k]" :label="f.l"
                :min="f.k === 'end' ? rule(r.name, u.id).start : ''"
              />

              <label v-else class="sc-tin sc-fld">
                <span>{{ f.l }}</span>
                <input v-model="rule(r.name, u.id)[f.k]" :type="f.t" dir="ltr" />
              </label>
            </template>
          </div>
        </div>
      </div>

      <p class="sc-hint" :class="{ err: firstIssue }">{{ firstIssue || 'قوانین همه‌ی موردها و نوع‌ها کامل است.' }}</p>
    </template>

    <div class="sc-foot">
      <button type="button" class="sc-back" @click="router.push({ name: 'business-schedule-units' })">بازگشت</button>
      <button type="button" class="sc-next" :disabled="!ready" @click="router.push({ name: 'business-pricing' })">ادامه</button>
    </div>
  </SetupFrame>
</template>
