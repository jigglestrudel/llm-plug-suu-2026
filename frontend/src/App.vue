<template>
  <div class="app">
    <h1>LLM Chatbot</h1>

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
import { ref, nextTick } from 'vue'

const input = ref('')
const loading = ref(false)
const messages = ref([])
const messagesEl = ref(null)

async function send() {
  if (!input.value.trim() || loading.value) return

  messages.value.push({ role: 'user', text: input.value })
  const prompt = input.value
  input.value = ''
  loading.value = true

  try {
    const res = await fetch('http://localhost:8000/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: prompt })
    })
    const data = await res.json()
    messages.value.push({ role: 'bot', text: data.answer })
  } catch (e) {
    messages.value.push({ role: 'bot', text: 'Błąd połączenia z chatbotem.' })
  } finally {
    loading.value = false
    await nextTick()
    messagesEl.value.scrollTop = messagesEl.value.scrollHeight
  }
}
</script>

<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: sans-serif; background: #f5f5f5; }

.app {
  max-width: 800px;
  margin: 2rem auto;
  padding: 1rem;
}

h1 {
  margin-bottom: 1rem;
  font-size: 1.5rem;
}

.chat-window {
  background: white;
  border-radius: 8px;
  border: 1px solid #ddd;
  display: flex;
  flex-direction: column;
  height: 70vh;
}

.messages {
  flex: 1;
  overflow-y: auto;
  padding: 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.message {
  padding: 0.6rem 1rem;
  border-radius: 8px;
  max-width: 75%;
  line-height: 1.5;
}

.message.user {
  background: #007bff;
  color: white;
  align-self: flex-end;
}

.message.bot {
  background: #f0f0f0;
  color: #333;
  align-self: flex-start;
}

.input-area {
  display: flex;
  gap: 0.5rem;
  padding: 1rem;
  border-top: 1px solid #ddd;
}

input {
  flex: 1;
  padding: 0.6rem 1rem;
  border: 1px solid #ddd;
  border-radius: 6px;
  font-size: 1rem;
}

button {
  padding: 0.6rem 1.2rem;
  background: #007bff;
  color: white;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 1rem;
}

button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
</style>