<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error && !data" class="error">{{ error }}</div>
    <div v-else>
      <div class="card budget-card">
        <div class="budget-row">
          <label class="budget-label" for="budget-slider">{{ t('restocking.budgetSlider') }}</label>
          <span class="budget-value">{{ money(budget) }}</span>
        </div>
        <input
          id="budget-slider"
          v-model.number="budget"
          class="budget-slider"
          type="range"
          min="0"
          :max="sliderMax"
          :step="STEP"
          :aria-label="t('restocking.budgetSlider')"
        />
        <div class="budget-scale">
          <span>{{ money(0) }}</span>
          <span v-if="refreshing" class="updating">{{ t('restocking.updating') }}</span>
          <span>{{ money(sliderMax) }}</span>
        </div>
      </div>

      <div v-if="error" class="error">{{ error }}</div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.budget') }}</div>
          <div class="stat-value">{{ money(budget) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.plannedSpend') }}</div>
          <div class="stat-value">{{ money(data ? data.total_cost : 0) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remainingBudget') }}</div>
          <div class="stat-value">{{ money(data ? data.remaining_budget : 0) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.longestLeadTime') }}</div>
          <div class="stat-value">{{ t('orders.daysCount', { count: data ? data.max_lead_time_days : 0 }) }}</div>
        </div>
      </div>

      <div v-if="confirmation" class="confirmation" role="status">
        <div class="confirmation-title">{{ t('restocking.confirmation.title') }}</div>
        <div class="confirmation-body">
          <span>{{ t('restocking.confirmation.orderNumber') }}: <strong>{{ confirmation.order_number }}</strong></span>
          <span>{{ t('restocking.confirmation.total') }}: <strong>{{ money(confirmation.total_value) }}</strong></span>
          <span>{{ t('restocking.confirmation.expectedDelivery') }}: <strong>{{ formatDate(confirmation.expected_delivery) }}</strong></span>
          <router-link to="/orders" class="confirmation-link">{{ t('restocking.confirmation.viewOrders') }}</router-link>
        </div>
      </div>
      <div v-if="submitError" class="error" role="alert">{{ submitError }}</div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ items.length }})</h3>
          <button class="place-order" type="button" :disabled="!canSubmit" @click="placeOrder">
            {{ submitting ? t('restocking.submitting') : t('restocking.placeOrder') }}
          </button>
        </div>
        <div v-if="items.length === 0" class="empty-state">{{ t('restocking.empty') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th class="num">{{ t('restocking.table.gap') }}</th>
                <th class="num">{{ t('restocking.table.quantity') }}</th>
                <th class="num">{{ t('restocking.table.unitCost') }}</th>
                <th class="num">{{ t('restocking.table.lineTotal') }}</th>
                <th class="num">{{ t('restocking.table.leadTime') }}</th>
                <th>{{ t('restocking.table.supplier') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in items" :key="item.sku">
                <td>
                  <div class="item-name">{{ translateProductName(item.name) }}</div>
                  <div class="item-sku">{{ item.sku }}</div>
                </td>
                <td>
                  <span :class="['badge', item.trend]">{{ t(`trends.${item.trend}`) }}</span>
                </td>
                <td class="num">{{ item.gap }}</td>
                <td class="num"><strong>{{ item.quantity }}</strong></td>
                <td class="num">{{ money(item.unit_cost, 2) }}</td>
                <td class="num"><strong>{{ money(item.line_total) }}</strong></td>
                <td class="num">{{ item.lead_time_days }}</td>
                <td>{{ item.supplier }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

const STEP = 1000
const DEBOUNCE_MS = 250

const { t, currentCurrency, currentLocale, translateProductName } = useI18n()

const loading = ref(true)
const refreshing = ref(false)
const error = ref(null)
const data = ref(null)
const budget = ref(0)
const sliderMax = ref(STEP)
const submitting = ref(false)
const submitError = ref(null)
const confirmation = ref(null)

let requestId = 0
let debounceTimer = null
const pending = ref(false)

const items = computed(() => (data.value ? data.value.items : []))
const canSubmit = computed(
  () => items.value.length > 0 && !loading.value && !refreshing.value && !pending.value && !submitting.value
)

const money = (amount, decimals = 0) => {
  const value = Number(amount) || 0
  return decimals > 0
    ? formatCurrencyWithDecimals(value, currentCurrency.value, decimals)
    : formatCurrency(value, currentCurrency.value)
}

const formatDate = (dateString) => {
  const date = new Date(dateString)
  if (isNaN(date.getTime())) return ''
  return date.toLocaleDateString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric'
  })
}

// Fetch recommendations; responses that arrive out of order are ignored.
const fetchRecommendations = async (amount) => {
  const id = ++requestId
  refreshing.value = true
  try {
    const result = await api.getRestockingRecommendations(amount)
    if (id !== requestId) return null
    data.value = result
    error.value = null
    return result
  } catch (err) {
    if (id !== requestId) return null
    error.value = t('restocking.loadError')
    console.error('Restocking load error:', err)
    return null
  } finally {
    if (id === requestId) refreshing.value = false
  }
}

const init = async () => {
  loading.value = true
  const first = await fetchRecommendations(0)
  if (first) {
    sliderMax.value = Math.max(STEP, Math.ceil(first.max_budget / STEP) * STEP)
    const initial = Math.round((sliderMax.value * 0.5) / STEP) * STEP
    // Setting budget triggers the watcher, which fetches the real recommendation.
    if (initial !== budget.value) {
      budget.value = initial
    } else {
      await fetchRecommendations(budget.value)
    }
  }
  loading.value = false
}

watch(budget, (value) => {
  if (loading.value) {
    // Initial default: fetch immediately without debounce.
    fetchRecommendations(value)
    return
  }
  pending.value = true
  clearTimeout(debounceTimer)
  debounceTimer = setTimeout(async () => {
    await fetchRecommendations(value)
    pending.value = false
  }, DEBOUNCE_MS)
})

const placeOrder = async () => {
  if (!canSubmit.value) return
  submitting.value = true
  submitError.value = null
  confirmation.value = null
  try {
    const order = await api.createRestockingOrder({
      budget: budget.value,
      items: items.value.map((item) => ({ sku: item.sku, quantity: item.quantity }))
    })
    confirmation.value = order
    await fetchRecommendations(budget.value)
  } catch (err) {
    const detail = err.response && err.response.data && err.response.data.detail
    if (typeof detail === 'string') {
      submitError.value = detail
    } else if (Array.isArray(detail) && detail.length > 0 && detail[0].msg) {
      submitError.value = detail.map((d) => d.msg).join('; ')
    } else {
      submitError.value = t('restocking.orderError')
    }
  } finally {
    submitting.value = false
  }
}

onMounted(init)
onBeforeUnmount(() => {
  clearTimeout(debounceTimer)
  requestId++
})
</script>

<style scoped>
.budget-card {
  padding: 1.5rem;
  margin-bottom: 1.5rem;
}

.budget-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 1rem;
}

.budget-label {
  font-size: 0.875rem;
  font-weight: 600;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.budget-value {
  font-size: 1.75rem;
  font-weight: 700;
  color: #0f172a;
}

.budget-slider {
  width: 100%;
  accent-color: #475569;
  cursor: pointer;
}

.budget-scale {
  display: flex;
  justify-content: space-between;
  margin-top: 0.5rem;
  font-size: 0.813rem;
  color: #64748b;
}

.updating {
  font-style: italic;
}

.confirmation {
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  border-left: 4px solid #10b981;
  border-radius: 8px;
  padding: 1rem 1.25rem;
  margin-bottom: 1.5rem;
  color: #0f172a;
}

.confirmation-title {
  font-weight: 700;
  margin-bottom: 0.5rem;
}

.confirmation-body {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem 1.5rem;
  font-size: 0.875rem;
}

.confirmation-link {
  color: #2563eb;
  font-weight: 600;
  text-decoration: none;
}

.confirmation-link:hover {
  text-decoration: underline;
}

.place-order {
  background: #0f172a;
  color: white;
  border: none;
  border-radius: 6px;
  padding: 0.5rem 1.25rem;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
}

.place-order:hover:not(:disabled) {
  background: #1e293b;
}

.place-order:disabled {
  background: #cbd5e1;
  color: #64748b;
  cursor: not-allowed;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.empty-state {
  padding: 2rem;
  text-align: center;
  color: #64748b;
}

.num {
  text-align: right;
}

.item-name {
  font-weight: 500;
  color: #0f172a;
}

.item-sku {
  font-size: 0.813rem;
  color: #64748b;
}
</style>
