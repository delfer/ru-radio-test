'use client';

import { useCallback, useEffect, useMemo, useState } from 'react';
import { Diagram } from './components/Diagram';
import questionData from './data/questions.json';
import { LessonArticle, TheoryLibrary } from './components/Theory';
import { LESSON_BY_ID } from './lib/theory';
import { readBackup, parseProgress, todayKey, type Stats, type Daily } from './lib/progress';

type Question = {
  id: number;
  question: string;
  options: string[];
  correct: number;
  categories: number[];
  topic: string;
  theory: string;
  theoryTopicId: string;
  image: string | null;
  imageAlt: string | null;
  source: string;
};
type PreparedQuestion = { question: Question; order: number[] };
type InstallPrompt = Event & { prompt: () => Promise<void>; userChoice: Promise<{ outcome: string }> };

const QUESTIONS = questionData as Question[];
const QUESTION_IDS = new Set(QUESTIONS.map((question) => question.id));
const STORAGE_KEY = 'radiozachet:v1';
const QUESTION_SOURCE = 'https://r9c.srr.ru/wp-content/uploads/2026/02/exam-voprosy2023.pdf';
const EXAM_RULES: Record<number, { draw: number; pass: number; time: number; label: string }> = {
  1: { draw: 45, pass: 40, time: 90, label: 'высшая' },
  2: { draw: 30, pass: 25, time: 60, label: 'основная' },
  3: { draw: 25, pass: 20, time: 60, label: 'новичок' },
  4: { draw: 20, pass: 15, time: 60, label: 'начальная' },
};

function shuffle(values: number[]) {
  const result = [...values];
  for (let index = result.length - 1; index > 0; index -= 1) {
    const target = Math.floor(Math.random() * (index + 1));
    [result[index], result[target]] = [result[target], result[index]];
  }
  return result;
}

function prepare(question: Question, randomize = true): PreparedQuestion {
  return { question, order: randomize ? shuffle([0, 1, 2, 3]) : [0, 1, 2, 3] };
}

function poolFor(category: number) {
  return QUESTIONS.filter((question) => question.categories.includes(category));
}

function nextRandom(category: number, stats: Stats, mode: 'all' | 'weak', exclude?: number) {
  const categoryPool = poolFor(category);
  const weak = categoryPool.filter((question) => (stats[question.id]?.incorrect ?? 0) > 0);
  const source = mode === 'weak' && weak.length ? weak : categoryPool;
  const candidates = source.filter((question) => question.id !== exclude);
  const weighted = candidates.length ? candidates : source;
  const tickets = weighted.flatMap((question) => {
    const item = stats[question.id];
    const weight = !item ? 5 : item.incorrect > item.correct ? 4 : item.incorrect ? 2 : 1;
    return Array.from({ length: weight }, () => question);
  });
  return tickets[Math.floor(Math.random() * tickets.length)] ?? categoryPool[0];
}

export default function Home() {
  const [category, setCategoryState] = useState(4);
  const [stats, setStats] = useState<Stats>({});
  const [daily, setDaily] = useState<Daily>({});
  const [prepared, setPrepared] = useState(() => prepare(QUESTIONS[4], false));
  const [selected, setSelected] = useState<number | null>(null);
  const [theoryOpen, setTheoryOpen] = useState(false);
  const [mode, setModeState] = useState<'all' | 'weak'>('all');
  const [view, setView] = useState<'study' | 'stats' | 'theory'>('study');
  const [libraryLessonId, setLibraryLessonId] = useState<string | null>(null);
  const [hydrated, setHydrated] = useState(false);
  const [online, setOnline] = useState(true);
  const [storageAvailable, setStorageAvailable] = useState(true);
  const [currentDay, setCurrentDay] = useState(todayKey);
  const [installPrompt, setInstallPrompt] = useState<InstallPrompt | null>(null);

  const categoryPool = useMemo(() => poolFor(category), [category]);
  const weakQuestions = useMemo(
    () => categoryPool
      .filter((question) => (stats[question.id]?.incorrect ?? 0) > 0)
      .sort((a, b) => {
        const aStat = stats[a.id];
        const bStat = stats[b.id];
        const aRate = aStat.incorrect / aStat.seen;
        const bRate = bStat.incorrect / bStat.seen;
        return bRate - aRate || bStat.incorrect - aStat.incorrect;
      }),
    [categoryPool, stats],
  );

  const summary = useMemo(() => {
    const entries = categoryPool.map((question) => stats[question.id]).filter(Boolean);
    const seen = entries.reduce((sum, item) => sum + item.seen, 0);
    const correct = entries.reduce((sum, item) => sum + item.correct, 0);
    const confident = categoryPool.filter((question) => {
      const item = stats[question.id];
      return item && item.seen >= 2 && item.incorrect === 0;
    }).length;
    const covered = entries.length;
    const readinessPoints = categoryPool.reduce((sum, question) => {
      const item = stats[question.id];
      if (!item) return sum;
      if (item.seen >= 2 && item.incorrect === 0) return sum + 1;
      return sum + Math.min(0.75, (item.correct / item.seen) * 0.65);
    }, 0);
    return {
      seen,
      correct,
      accuracy: seen ? Math.round((correct / seen) * 100) : 0,
      confident,
      covered,
      readiness: Math.round((readinessPoints / categoryPool.length) * 100),
    };
  }, [categoryPool, stats]);

  const today = daily[currentDay] ?? { answered: 0, correct: 0 };
  const lesson = LESSON_BY_ID[prepared.question.theoryTopicId];
  const currentStat = stats[prepared.question.id];
  const answeredCorrectly = selected === prepared.question.correct;

  useEffect(() => {
    let savedCategory = 4;
    let savedStats: Stats = {};
    try {
      const saved = parseProgress(localStorage.getItem(STORAGE_KEY), QUESTION_IDS);
      savedCategory = saved.category;
      savedStats = saved.stats;
      // Browser storage is unavailable during SSR; hydrate after the matching first render.
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setCategoryState(savedCategory);
      setStats(savedStats);
      setDaily(saved.daily);
    } catch {
      setStorageAvailable(false);
    }
    setPrepared(prepare(nextRandom(savedCategory, savedStats, 'all')));
    setOnline(navigator.onLine);
    setHydrated(true);
    if (process.env.NODE_ENV === 'production' && 'serviceWorker' in navigator) {
      navigator.serviceWorker.register('./sw.js')
        .then((registration) => registration.update())
        .catch(() => undefined);
    }

    const onOnline = () => setOnline(true);
    const onOffline = () => setOnline(false);
    const updateDay = () => setCurrentDay(todayKey());
    updateDay();
    const dayTimer = window.setInterval(updateDay, 30_000);
    const onInstall = (event: Event) => {
      event.preventDefault();
      setInstallPrompt(event as InstallPrompt);
    };
    window.addEventListener('online', onOnline);
    window.addEventListener('offline', onOffline);
    window.addEventListener('beforeinstallprompt', onInstall);
    document.addEventListener('visibilitychange', updateDay);
    return () => {
      window.removeEventListener('online', onOnline);
      window.removeEventListener('offline', onOffline);
      window.removeEventListener('beforeinstallprompt', onInstall);
      document.removeEventListener('visibilitychange', updateDay);
      window.clearInterval(dayTimer);
    };
  }, []);

  useEffect(() => {
    if (!hydrated) return;
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify({ category, stats, daily }));
      // Reflect whether synchronizing with the browser's external storage succeeded.
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setStorageAvailable(true);
    } catch {
      setStorageAvailable(false);
    }
  }, [category, stats, daily, hydrated]);

  const showNext = useCallback((nextMode = mode, nextCategory = category) => {
    setPrepared((current) => prepare(nextRandom(nextCategory, stats, nextMode, current.question.id)));
    setSelected(null);
    setTheoryOpen(false);
  }, [category, mode, stats]);

  const answer = useCallback((optionIndex: number) => {
    if (!hydrated || selected !== null) return;
    const correct = optionIndex === prepared.question.correct;
    const id = String(prepared.question.id);
    const now = new Date().toISOString();
    setSelected(optionIndex);
    setStats((previous) => {
      const old = previous[id] ?? { seen: 0, correct: 0, incorrect: 0, streak: 0, bestStreak: 0, lastAnswered: now };
      const streak = correct ? old.streak + 1 : 0;
      return {
        ...previous,
        [id]: {
          seen: old.seen + 1,
          correct: old.correct + (correct ? 1 : 0),
          incorrect: old.incorrect + (correct ? 0 : 1),
          streak,
          bestStreak: Math.max(old.bestStreak, streak),
          lastAnswered: now,
        },
      };
    });
    const day = todayKey();
    setCurrentDay(day);
    setDaily((previous) => ({
      ...previous,
      [day]: {
        answered: (previous[day]?.answered ?? 0) + 1,
        correct: (previous[day]?.correct ?? 0) + (correct ? 1 : 0),
      },
    }));
  }, [hydrated, prepared.question, selected]);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (document.querySelector('dialog[open]')) return;
      if (view !== 'study' || !hydrated || event.repeat || event.ctrlKey || event.metaKey || event.altKey) return;
      const target = event.target;
      if (target instanceof HTMLElement) {
        if (target.isContentEditable || target.closest('input, textarea, select')) return;
        // Enter must activate the focused control, rather than also skipping a question.
        if (event.key === 'Enter' && target.closest('a, button')) return;
      }
      const number = Number(event.key);
      if (selected === null && /^[1-4]$/.test(event.key)) answer(prepared.order[number - 1]);
      if ((event.key === 'n' || event.key === 'т' || event.key === 'Enter') && selected !== null) showNext();
      if (event.key === 't' || event.key === 'е') setTheoryOpen((value) => !value);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [answer, hydrated, prepared.order, selected, showNext, view]);

  function changeCategory(nextCategory: number) {
    setCategoryState(nextCategory);
    setPrepared(prepare(nextRandom(nextCategory, stats, mode)));
    setSelected(null);
    setTheoryOpen(false);
  }

  function changeMode(nextMode: 'all' | 'weak') {
    setModeState(nextMode);
    setView('study');
    setPrepared(prepare(nextRandom(category, stats, nextMode)));
    setSelected(null);
    setTheoryOpen(false);
  }

  function practice(question: Question, fromLibrary = false) {
    if (!question.categories.includes(category)) setCategoryState(Math.max(...question.categories));
    setPrepared(prepare(question));
    setModeState(fromLibrary ? 'all' : 'weak');
    setView('study');
    setSelected(null);
    setTheoryOpen(false);
  }

  function openTheory(id: string | null = null) {
    setLibraryLessonId(id);
    setView('theory');
    window.scrollTo({ top: 0, behavior: 'instant' });
  }

  function openTheoryQuestion(id: number) {
    const question = QUESTIONS.find((item) => item.id === id);
    if (!question) return;
    practice(question, true);
    window.scrollTo({ top: 0, behavior: 'instant' });
  }

  function exportProgress() {
    const raw = JSON.stringify({ format: STORAGE_KEY, category, stats, daily });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([raw], { type: 'application/json' }));
    link.download = `radiozachet-${todayKey()}.json`;
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(link.href), 60000);
    navigator.storage?.persist?.().catch(() => undefined);
  }

  async function restoreProgress(file: File) {
    try {
      if (file.size > 2000000) throw Error();
      const saved = readBackup(await file.text(), QUESTION_IDS);
      if (!window.confirm(`Заменить статистику копией? Вопросов в копии — ${Object.keys(saved.stats).length}.`)) return;
      setStats(saved.stats);
      setDaily(saved.daily);
      setCategoryState(saved.category);
      setModeState('all');
      setPrepared(prepare(nextRandom(saved.category, saved.stats, 'all')));
      setSelected(null);
      setTheoryOpen(false);
    } catch {
      window.alert('Не удалось прочитать копию Радиозачёта. Проверьте файл JSON.');
    }
  }

  function resetProgress() {
    if (!window.confirm('Сбросить всю локальную статистику? Это действие нельзя отменить.')) return;
    setStats({});
    setDaily({});
    setModeState('all');
    setPrepared(prepare(nextRandom(category, {}, 'all')));
    setSelected(null);
    setTheoryOpen(false);
  }

  async function install() {
    if (!installPrompt) return;
    await installPrompt.prompt();
    await installPrompt.userChoice;
    setInstallPrompt(null);
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <button className="brand" onClick={() => setView('study')} aria-label="На главную">
          <span className="brand-mark">R</span>
          <span>Радиозачёт</span>
        </button>
        <nav className="desktop-nav" aria-label="Разделы">
          <button className={view === 'study' ? 'active' : ''} onClick={() => setView('study')}>Тренировка</button>
          <button className={view === 'theory' ? 'active' : ''} onClick={() => openTheory()}>Теория</button>
          <button className={view === 'stats' ? 'active' : ''} onClick={() => setView('stats')}>Статистика</button>
        </nav>
        <div className="header-actions">
          <span className={`network ${online ? '' : 'offline'}`}><i />{online ? 'в сети' : 'без сети'}</span>
          {installPrompt && <button className="install-button" onClick={install}>Установить</button>}
        </div>
      </header>

      {!storageAvailable && <p className="storage-notice" role="status">Браузер не разрешил сохранить прогресс. Тренировка работает, но ответы сохранятся только до закрытия страницы.</p>}

      {view !== 'theory' && <section className="control-row">
        <div className="category-control">
          <span>Категория</span>
          <div>{[4, 3, 2, 1].map((item) => <button key={item} className={category === item ? 'active' : ''} onClick={() => changeCategory(item)}>{item}</button>)}</div>
        </div>
        <div className="exam-note">
          <strong>{EXAM_RULES[category].draw} вопросов</strong>
          <span>зачёт {EXAM_RULES[category].pass}/{EXAM_RULES[category].draw} · {EXAM_RULES[category].time} мин</span>
        </div>
      </section>}

      {view === 'study' ? (
        <section className="study-layout">
          <aside className="side-panel">
            <p className="eyebrow">Сегодня</p>
            <strong className="day-score">{today.answered}</strong>
            <span className="muted">вопросов пройдено</span>
            <div className="mini-stats">
              <div><b>{today.correct}</b><span>верно</span></div>
              <div><b>{today.answered - today.correct}</b><span>ошибки</span></div>
            </div>
            <div className="mode-switch" aria-label="Режим тренировки">
              <button className={mode === 'all' ? 'active' : ''} onClick={() => changeMode('all')}>Все вопросы</button>
              <button className={mode === 'weak' ? 'active' : ''} onClick={() => changeMode('weak')} disabled={!weakQuestions.length}>Ошибки <b>{weakQuestions.length}</b></button>
            </div>
          </aside>

          <article className="question-card">
            <div className="question-meta">
              <span className="topic-pill">{LESSON_BY_ID[prepared.question.theoryTopicId].title}</span>
              <span className="question-number">№ {prepared.question.id} · пул {categoryPool.length}</span>
            </div>
            <h1>{prepared.question.question}</h1>
            {prepared.question.image && (
              <figure className="question-image">
                <Diagram src={prepared.question.image} alt={prepared.question.imageAlt ?? 'Схема вопроса'} />
                <figcaption>Иллюстрация из официального перечня · открыть крупнее</figcaption>
              </figure>
            )}
            <div className="answers" role="group" aria-label="Варианты ответа">
              {prepared.order.map((optionIndex, displayIndex) => {
                const isSelected = selected === optionIndex;
                const isCorrect = selected !== null && optionIndex === prepared.question.correct;
                const isWrong = isSelected && !isCorrect;
                return (
                  <button
                    key={optionIndex}
                    className={`${isCorrect ? 'correct' : ''} ${isWrong ? 'wrong' : ''}`}
                    onClick={() => answer(optionIndex)}
                    disabled={!hydrated || selected !== null}
                    aria-pressed={isSelected}
                  >
                    <span>{displayIndex + 1}</span>{prepared.question.options[optionIndex]}
                    {isCorrect && <i className="answer-mark">✓</i>}
                    {isWrong && <i className="answer-mark">×</i>}
                  </button>
                );
              })}
            </div>

            {selected !== null && (
              <div className={`answer-result ${answeredCorrectly ? 'success' : 'failure'}`} role="status">
                <div><strong>{answeredCorrectly ? 'Верно' : 'Есть ошибка'}</strong><span>{answeredCorrectly ? 'Ответ закреплён в статистике' : 'Этот вопрос попадёт в режим повторения'}</span></div>
                <button onClick={() => showNext()}>Следующий <span>→</span></button>
              </div>
            )}

            <button className="theory-toggle" onClick={() => setTheoryOpen((value) => !value)} aria-expanded={theoryOpen}>
              <span><b>Теория по теме</b><small>{LESSON_BY_ID[prepared.question.theoryTopicId].title}</small></span><i>{theoryOpen ? '−' : '+'}</i>
            </button>
            {theoryOpen && (
              <div className="theory-panel">
                <div className="question-explanation">
                  <h2>{lesson.title}</h2>
                  <p>{lesson.summary}</p>
                  <p className="self-check"><b>Проверьте себя. </b>{lesson.selfCheck}</p>
                  {selected !== null && <><h2>Как рассуждать в вопросе №{prepared.question.id}</h2><p>{prepared.question.theory}</p></>}
                </div>
                <details key={lesson.id}>
                  <summary>Разобрать тему подробнее · {lesson.minutes} мин</summary>
                  <LessonArticle lesson={lesson} questions={QUESTIONS} currentId={prepared.question.id} onQuestion={openTheoryQuestion} onCatalog={() => openTheory(lesson.id)} />
                </details>
              </div>
            )}
          </article>

          <aside className="progress-panel">
            <p className="eyebrow">Готовность</p>
            <div className="progress-ring" style={{ '--progress': `${summary.readiness * 3.6}deg` } as React.CSSProperties}><strong>{summary.readiness}%</strong><span>к экзамену</span></div>
            <div className="legend"><span><i className="good" />Всегда верно</span><b>{summary.confident}</b></div>
            <div className="legend"><span><i className="weak" />С ошибками</span><b>{weakQuestions.length}</b></div>
            <div className="legend"><span><i className="seen" />Встречалось</span><b>{summary.covered}/{categoryPool.length}</b></div>
            {currentStat && <p className="ticket-history">Этот вопрос: {currentStat.correct}/{currentStat.seen} верно · серия {currentStat.streak}</p>}
          </aside>

        </section>
      ) : view === 'theory' ? (
        <TheoryLibrary key={libraryLessonId ?? 'catalog'} questions={QUESTIONS} initialId={libraryLessonId} onQuestion={openTheoryQuestion} />
      ) : (
        <section className="stats-view">
          <div className="stats-heading">
            <div><p className="eyebrow">Категория {category} · {EXAM_RULES[category].label}</p><h1>Картина подготовки</h1><p>Статистика хранится только на этом устройстве и работает без регистрации.</p></div>
            <button className="reset-button" onClick={resetProgress}>Сбросить прогресс</button>
          </div>
          <details className="backup">
            <summary>Обновление и резервная копия</summary>
            <p>Для обновления закройте приложение полностью и снова откройте его с того же значка при наличии сети. Удалять значок не нужно. Перед переустановкой сохраните копию в «Файлы» и восстановите её в установленном приложении.</p>
            <button onClick={exportProgress}>Сохранить копию</button>
            <label>Восстановить из файла<input type="file" accept=".json,application/json" onChange={event => {
              const file = event.target.files?.[0];
              event.target.value = '';
              if (file) void restoreProgress(file);
            }} /></label>
          </details>
          <div className="stats-grid">
            <article><span>Точность</span><strong>{summary.accuracy}%</strong><small>{summary.correct} верных из {summary.seen}</small></article>
            <article><span>Покрытие</span><strong>{summary.covered}</strong><small>из {categoryPool.length} встречались</small></article>
            <article><span>Всегда верно</span><strong>{summary.confident}</strong><small>минимум 2 успешных ответа</small></article>
            <article className="accent"><span>Подтянуть</span><strong>{weakQuestions.length}</strong><small>вопросов с ошибками</small></article>
          </div>
          <div className="weak-section">
            <div className="section-title"><div><p className="eyebrow">Зона внимания</p><h2>Чаще всего ошибаетесь</h2></div>{weakQuestions.length > 0 && <button onClick={() => changeMode('weak')}>Тренировать все →</button>}</div>
            {weakQuestions.length ? (
              <div className="weak-list">
                {weakQuestions.slice(0, 12).map((question) => {
                  const item = stats[question.id];
                  const rate = Math.round((item.incorrect / item.seen) * 100);
                  return (
                    <button key={question.id} onClick={() => practice(question)}>
                      <span className="weak-id">№ {question.id}</span>
                      <span className="weak-copy"><b>{question.question}</b><small>{question.topic}</small></span>
                      <span className="error-rate"><b>{rate}%</b><small>ошибок</small></span>
                      <i>→</i>
                    </button>
                  );
                })}
              </div>
            ) : (
              <div className="empty-state"><span>73!</span><h3>Ошибок пока нет</h3><p>Ответьте хотя бы на несколько вопросов — здесь появится персональный список для повторения.</p><button onClick={() => setView('study')}>Начать тренировку</button></div>
            )}
          </div>
          <footer className="source-footer">
            <p>База содержит официальный перечень из 426 вопросов и ответы. Нормативные формулировки могут обновляться — перед экзаменом сверяйтесь с СРР.</p>
            <a href={QUESTION_SOURCE} target="_blank" rel="noreferrer">Перечень вопросов ↗</a>
          </footer>
        </section>
      )}
      <nav className="mobile-nav" aria-label="Разделы">
        <button className={view === 'study' && mode === 'all' ? 'active' : ''} onClick={() => changeMode('all')}><span>⌁</span>Учить</button>
        <button className={view === 'theory' ? 'active' : ''} onClick={() => openTheory()}><span>▤</span>Теория</button>
        <button className={view === 'study' && mode === 'weak' ? 'active' : ''} onClick={() => changeMode('weak')} disabled={!weakQuestions.length}><span>↺</span>Ошибки</button>
        <button className={view === 'stats' ? 'active' : ''} onClick={() => setView('stats')}><span>▥</span>Статистика</button>
      </nav>
    </main>
  );
}
