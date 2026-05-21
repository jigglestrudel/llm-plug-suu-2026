<template>
  <div class="app">
    <h1>LLM Chatbot</h1>

    <div class="settings-panel">
      <div class="control-group">
        <label for="provider-select">Dostawca API:</label>
        <select id="provider-select" v-model="selectedProviderId" :disabled="loading">
          <option 
            v-for="prov in providers" 
            :key="prov.id" 
            :value="prov.id"
            :disabled="!prov.configured"
          >
            {{ prov.name }} {{ prov.configured ? '' : '(brak klucza w .env)' }}
          </option>
        </select>
      </div>

      <div class="control-group">
        <label for="model-select">Model językowy:</label>
        <select id="model-select" v-model="selectedModel" :disabled="loading || !availableModels.length">
          <option v-for="mod in availableModels" :key="mod" :value="mod">
            {{ mod }}
          </option>
        </select>
      </div>
    </div>

    <div class="test-panel">
      <strong>Narzędzia testowe:</strong>
      <button @click="triggerError" class="btn-error" :disabled="loading"> Wywołaj błąd</button>
      <button @click="generateTraffic" class="btn-traffic" :disabled="loading"> Generuj ruch (5x Mock)</button>
    </div>

    <div class="chat-window">
      <div class="messages" ref="messagesEl">
        <div
          v-for="(msg, i) in messages"
          :key="i"
          :class="['message', msg.role]"
        >
          {{ msg.text }}
        </div>
      </div>

      <div class="input-area">
        <input
          v-model="input"
          @keyup.enter="send"
          placeholder="Napisz wiadomość..."
          :disabled="loading"
        />
        <button @click="send" :disabled="loading">
          {{ loading ? '...' : 'Wyślij' }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick, onMounted, watch } from 'vue'

const API_BASE_URL = import.meta.env.VITE_CHATBOT_API_URL || 'http://localhost:8000'

const input = ref('')
const loading = ref(false)
const messages = ref([])
const messagesEl = ref(null)

const providers = ref([])
const selectedProviderId = ref('')
const availableModels = ref([])
const selectedModel = ref('')

async function fetchModels() {
  try {
    const res = await fetch(`${API_BASE_URL}/models`)
    const data = await res.json()
    providers.value = data.providers
    
    const activeProvider = providers.value.find(p => p.configured) || providers.value[0]
    if (activeProvider) {
      selectedProviderId.value = activeProvider.id
      updateModelsDropdown()
    }
  } catch (e) {
    messages.value.push({ role: 'bot', text: 'Błąd podczas pobierania konfiguracji modeli z backendu.' })
  }
}

function updateModelsDropdown() {
  const currentProvider = providers.value.find(p => p.id === selectedProviderId.value)
  if (currentProvider) {
    availableModels.value = currentProvider.models
    selectedModel.value = currentProvider.models[0] || ''
  }
}

watch(selectedProviderId, () => {
  updateModelsDropdown()
})

async function sendChatRequest(messageText) {
  const res = await fetch(`${API_BASE_URL}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ 
      message: messageText,
      provider: selectedProviderId.value,
      model: selectedModel.value
    })
  })
  return await res.json()
}

async function send() {
  if (!input.value.trim() || loading.value) return

  messages.value.push({ role: 'user', text: input.value })
  const prompt = input.value
  input.value = ''
  loading.value = true

  try {
    const data = await sendChatRequest(prompt)
    if (data.error) {
      messages.value.push({ role: 'bot', text: `Błąd API: ${data.error}` })
    } else {
      messages.value.push({ role: 'bot', text: data.answer })
    }
  } catch (e) {
    messages.value.push({ role: 'bot', text: 'Błąd połączenia z chatbotem.' })
  } finally {
    loading.value = false
    await nextTick()
    messagesEl.value.scrollTop = messagesEl.value.scrollHeight
  }
}

async function triggerError() {
  messages.value.push({ role: 'user', text: '[Test] Symulacja błędu...' })
  loading.value = true
  try {
    const data = await sendChatRequest("FORCE_ERROR_TEST")
    messages.value.push({ role: 'bot', text: `Błąd zarejestrowany: ${data.error}` })
  } catch (e) {
    messages.value.push({ role: 'bot', text: 'Błąd sieci.' })
  } finally {
    loading.value = false
    await nextTick()
    messagesEl.value.scrollTop = messagesEl.value.scrollHeight
  }
}

async function generateTraffic() {
  messages.value.push({ role: 'user', text: '[Test] Wysyłanie 5 darmowych zapytań do lokalnego Mocka...' })
  loading.value = true
  
  try {
    const promises = Array.from({ length: 5 }).map((_, idx) => 
      fetch(`${API_BASE_URL}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          message: `Szybkie zapytanie testowe numer ${idx + 1}`,
          provider: 'mock',
          model: 'mock-load-test'
        })
      })
    )
    
    await Promise.all(promises)
    messages.value.push({ role: 'bot', text: '✅ Wysłano i obsłużono 5 zapytań bez zużycia tokenów API.' })
  } catch (e) {
    messages.value.push({ role: 'bot', text: 'Wystąpił problem podczas generowania ruchu.' })
  } finally {
    loading.value = false
    await nextTick()
    messagesEl.value.scrollTop = messagesEl.value.scrollHeight
  }
}

onMounted(() => {
  fetchModels()
})
</script>

<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: sans-serif; background: #f5f5f5; }

.app { max-width: 800px; margin: 2rem auto; padding: 1rem; }
h1 { margin-bottom: 1rem; font-size: 1.5rem; }

.settings-panel { display: flex; gap: 1.5rem; background: white; padding: 1rem; border-radius: 8px; border: 1px solid #ddd; margin-bottom: 1rem; }
.control-group { display: flex; flex-direction: column; gap: 0.35rem; flex: 1; }
.control-group label { font-size: 0.85rem; font-weight: bold; color: #555; }
.control-group select { padding: 0.6rem; border: 1px solid #ddd; border-radius: 6px; font-size: 0.95rem; background: #fff; cursor: pointer; }
.control-group select:disabled { background: #eaeaea; cursor: not-allowed; }

.test-panel { display: flex; align-items: center; gap: 1rem; background: #fff3cd; padding: 0.75rem 1rem; border-radius: 8px; border: 1px solid #ffeeba; margin-bottom: 1rem; }
.test-panel strong { font-size: 0.9rem; color: #856404; }
.btn-error { background: #dc3545; color: white; padding: 0.4rem 0.8rem; border: none; border-radius: 4px; cursor: pointer; }
.btn-error:hover { background: #c82333; }
.btn-traffic { background: #28a745; color: white; padding: 0.4rem 0.8rem; border: none; border-radius: 4px; cursor: pointer; }
.btn-traffic:hover { background: #218838; }

.chat-window { background: white; border-radius: 8px; border: 1px solid #ddd; display: flex; flex-direction: column; height: 55vh; }
.messages { flex: 1; overflow-y: auto; padding: 1rem; display: flex; flex-direction: column; gap: 0.75rem; }
.message { padding: 0.6rem 1rem; border-radius: 8px; max-width: 75%; line-height: 1.5; }
.message.user { background: #007bff; color: white; align-self: flex-end; }
.message.bot { background: #f0f0f0; color: #333; align-self: flex-start; }

.input-area { display: flex; gap: 0.5rem; padding: 1rem; border-top: 1px solid #ddd; }
input { flex: 1; padding: 0.6rem 1rem; border: 1px solid #ddd; border-radius: 6px; font-size: 1rem; }
button { padding: 0.6rem 1.2rem; background: #007bff; color: white; border: none; border-radius: 6px; cursor: pointer; font-size: 1rem; }
button:disabled { opacity: 0.5; cursor: not-allowed; }
</style>
