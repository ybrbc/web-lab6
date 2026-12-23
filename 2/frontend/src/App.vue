<script setup>
import { computed, onBeforeUnmount, ref } from 'vue'

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '')

const query = ref('')
const papers = ref([])
const selectedPaper = ref(null)
const translatedText = ref('')

const isSearching = ref(false)
const isTranslating = ref(false)
const searchError = ref('')
const translationError = ref('')
const hasSearched = ref(false)

let searchController
let translationController

const canSearch = computed(() => query.value.trim().length > 0 && !isSearching.value)
const selectedAbstract = computed(() => selectedPaper.value?.summary?.trim() ?? '')

function getErrorMessage(payload, fallback) {
  const detail = payload?.detail

  if (typeof detail === 'string') {
    return detail
  }

  if (Array.isArray(detail)) {
    return detail
      .map((item) => item.msg ?? String(item))
      .join('; ')
  }

  return fallback
}

async function requestJson(path, options = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, options)
  const payload = await response.json().catch(() => null)

  if (!response.ok) {
    throw new Error(getErrorMessage(payload, `Ошибка сервера (${response.status}).`))
  }

  return payload
}

function formatAuthors(authors) {
  if (!Array.isArray(authors) || authors.length === 0) {
    return 'Авторы не указаны'
  }

  if (authors.length <= 3) {
    return authors.join(', ')
  }

  return `${authors.slice(0, 3).join(', ')} и ещё ${authors.length - 3}`
}

function formatDate(value) {
  if (!value) return 'Дата неизвестна'

  const date = new Date(`${value}T00:00:00`)
  if (Number.isNaN(date.getTime())) return value

  return new Intl.DateTimeFormat('ru-RU', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  }).format(date)
}

async function searchArticles() {
  const searchQuery = query.value.trim()
  if (!searchQuery) return

  searchController?.abort()
  translationController?.abort()

  const controller = new AbortController()
  searchController = controller

  isSearching.value = true
  isTranslating.value = false
  searchError.value = ''
  translationError.value = ''
  translatedText.value = ''
  selectedPaper.value = null
  papers.value = []
  hasSearched.value = true

  try {
    const params = new URLSearchParams({ query: searchQuery })
    const result = await requestJson(`/api/arxiv/search?${params}`, {
      signal: controller.signal,
    })

    if (!controller.signal.aborted) {
      papers.value = Array.isArray(result) ? result : []
    }
  } catch (error) {
    if (error.name !== 'AbortError' && !controller.signal.aborted) {
      searchError.value = error.message || 'Не удалось выполнить поиск.'
    }
  } finally {
    if (searchController === controller) {
      isSearching.value = false
      searchController = undefined
    }
  }
}

function selectPaper(paper) {
  translationController?.abort()
  translationController = undefined
  isTranslating.value = false

  selectedPaper.value = paper
  translatedText.value = ''
  translationError.value = ''
}

async function translateSelectedAbstract() {
  const paper = selectedPaper.value
  const abstract = paper?.summary?.trim()

  if (!paper || !abstract) {
    translationError.value = 'У выбранной статьи нет аннотации для перевода.'
    return
  }

  translationController?.abort()
  const controller = new AbortController()
  translationController = controller

  isTranslating.value = true
  translationError.value = ''
  translatedText.value = ''

  try {
    const result = await requestJson('/api/arxiv/translate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ abstract }),
      signal: controller.signal,
    })

    if (
      !controller.signal.aborted &&
      selectedPaper.value?.link === paper.link
    ) {
      translatedText.value = result?.translated_text ?? ''
    }
  } catch (error) {
    if (error.name !== 'AbortError' && !controller.signal.aborted) {
      translationError.value = error.message || 'Не удалось перевести аннотацию.'
    }
  } finally {
    if (translationController === controller) {
      isTranslating.value = false
      translationController = undefined
    }
  }
}

onBeforeUnmount(() => {
  searchController?.abort()
  translationController?.abort()
})
</script>

<template>
  <div class="page-shell">
    <header class="topbar">
      <a class="brand" href="#top" aria-label="На главную">
        <span class="brand-mark">a</span>
        <span>paper<span class="brand-light">finder</span></span>
      </a>
      <span class="topbar-label">Научные публикации arXiv</span>
    </header>

    <main id="top" class="main-content">
      <section class="intro">
        <p class="eyebrow">ИССЛЕДУЙТЕ НАУЧНЫЕ РАБОТЫ</p>
        <h1>Найдите статью.<br /><span>Разберитесь в главном.</span></h1>
        <p class="intro-text">
          Ищите публикации arXiv по названию и переводите аннотацию
          интересующей вас статьи на русский язык.
        </p>

        <form class="search-form" @submit.prevent="searchArticles">
          <label class="search-label" for="search-query">Что будем искать?</label>
          <div class="search-controls">
            <div class="search-input-wrap">
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <circle cx="10.8" cy="10.8" r="6.8" />
                <path d="m16 16 4.5 4.5" />
              </svg>
              <input
                id="search-query"
                v-model="query"
                type="search"
                maxlength="200"
                placeholder="Например, neural networks"
                autocomplete="off"
              />
            </div>
            <button class="search-button" type="submit" :disabled="!canSearch">
              <span v-if="isSearching" class="spinner spinner-light"></span>
              {{ isSearching ? 'Ищем…' : 'Найти статьи' }}
              <span v-if="!isSearching" aria-hidden="true">↗</span>
            </button>
          </div>
          <p class="search-hint">Поиск выполняется по названиям статей. Максимум 10 результатов.</p>
        </form>
      </section>

      <section class="workspace" aria-live="polite">
        <div class="results-column">
          <div class="section-heading">
            <div>
              <p class="eyebrow">БИБЛИОТЕКА</p>
              <h2>Результаты поиска</h2>
            </div>
            <span v-if="papers.length" class="result-count">{{ papers.length }} статей</span>
          </div>

          <div v-if="isSearching" class="state-card state-loading">
            <span class="spinner"></span>
            <span>Получаем статьи с arXiv…</span>
          </div>

          <div v-else-if="searchError" class="state-card state-error" role="alert">
            <span class="state-icon">!</span>
            <div>
              <strong>Не удалось выполнить поиск</strong>
              <p>{{ searchError }}</p>
            </div>
          </div>

          <div v-else-if="hasSearched && papers.length === 0" class="state-card state-empty">
            <span class="state-icon">⌕</span>
            <strong>Ничего не найдено</strong>
            <p>Попробуйте изменить поисковый запрос.</p>
          </div>

          <div v-else-if="!hasSearched" class="state-card state-empty">
            <span class="state-icon">⌕</span>
            <strong>Здесь появятся найденные статьи</strong>
            <p>Введите название или ключевые слова в поле выше.</p>
          </div>

          <div v-else class="paper-list">
            <article
              v-for="(paper, index) in papers"
              :key="paper.link"
              class="paper-card"
              :class="{ 'paper-card-selected': selectedPaper?.link === paper.link }"
            >
              <div class="paper-index">{{ String(index + 1).padStart(2, '0') }}</div>
              <div class="paper-content">
                <p class="paper-date">{{ formatDate(paper.published) }}</p>
                <h3>{{ paper.title }}</h3>
                <p class="paper-authors">{{ formatAuthors(paper.authors) }}</p>
                <div class="paper-actions">
                  <button
                    class="text-button"
                    type="button"
                    :aria-pressed="selectedPaper?.link === paper.link"
                    @click="selectPaper(paper)"
                  >
                    {{ selectedPaper?.link === paper.link ? 'Статья выбрана' : 'Открыть аннотацию' }}
                    <span aria-hidden="true">→</span>
                  </button>
                  <a :href="paper.link" target="_blank" rel="noopener noreferrer" class="external-link">
                    arXiv <span aria-hidden="true">↗</span>
                  </a>
                </div>
              </div>
            </article>
          </div>
        </div>

        <aside class="detail-column">
          <div class="detail-sticky">
            <template v-if="selectedPaper">
              <div class="detail-heading">
                <p class="eyebrow">ВЫБРАННАЯ СТАТЬЯ</p>
                <span class="selected-indicator"><span></span> Выбрана</span>
              </div>
              <h2 class="detail-title">{{ selectedPaper.title }}</h2>
              <div class="detail-meta">
                <span>{{ formatDate(selectedPaper.published) }}</span>
                <span>{{ selectedPaper.authors?.length ?? 0 }} авторов</span>
              </div>

              <div class="abstract-block">
                <h3>Оригинальная аннотация</h3>
                <p v-if="selectedAbstract" class="abstract-text">{{ selectedAbstract }}</p>
                <p v-else class="muted-text">У этой статьи нет аннотации.</p>
              </div>

              <div class="translation-action">
                <button
                  class="translate-button"
                  type="button"
                  :disabled="!selectedAbstract || isTranslating"
                  @click="translateSelectedAbstract"
                >
                  <span v-if="isTranslating" class="spinner spinner-light"></span>
                  <span v-else aria-hidden="true">文</span>
                  {{ isTranslating ? 'Переводим…' : translatedText ? 'Перевести ещё раз' : 'Перевести аннотацию' }}
                </button>
                <p>Переводится только выбранная статья.</p>
              </div>

              <div v-if="translationError" class="inline-error" role="alert">
                {{ translationError }}
              </div>

              <section v-if="translatedText" class="translated-block">
                <div class="translated-heading">
                  <h3>Перевод на русский</h3>
                  <span>RU</span>
                </div>
                <p class="abstract-text">{{ translatedText }}</p>
              </section>
            </template>

            <div v-else class="detail-placeholder">
              <div class="placeholder-art" aria-hidden="true">
                <span class="placeholder-page page-back"></span>
                <span class="placeholder-page page-front">
                  <i></i><i></i><i></i><b></b>
                </span>
                <span class="placeholder-spark">✳</span>
              </div>
              <p class="eyebrow">ВАШЕ ИССЛЕДОВАНИЕ</p>
              <h2>Выберите статью из списка</h2>
              <p>Здесь появится аннотация. Вы сможете прочитать оригинал и запросить перевод на русский.</p>
            </div>
          </div>
        </aside>
      </section>
    </main>

    <footer class="footer">
      <span>Источник публикаций: <a href="https://arxiv.org" target="_blank" rel="noopener noreferrer">arXiv.org</a></span>
      <span>Учебный проект · Vue.js</span>
    </footer>
  </div>
</template>
