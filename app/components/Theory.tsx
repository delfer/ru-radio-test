'use client';

import { useMemo, useRef, useState } from 'react';
import { COURSE, filterLessons, LESSONS, LESSON_BY_ID, type Lesson, type TheoryBlock, type TheoryQuestion } from '../lib/theory';

function Block({ block }: { block: TheoryBlock }) {
  switch (block.kind) {
    case 'heading': return <h3>{block.text}</h3>;
    case 'paragraph': return <p>{block.text}</p>;
    case 'note': return <aside className="lesson-note"><p>{block.text}</p></aside>;
    case 'formula': return <div className="lesson-formula"><span>Формула</span><p>{block.text}</p></div>;
    case 'list': return <ul>{block.items.map((item) => <li key={item}>{item}</li>)}</ul>;
    case 'table': return <div className="lesson-table-scroll" role="region" aria-label={block.headers.join(', ')} tabIndex={0}><table><thead><tr>{block.headers.map((cell) => <th scope="col" key={cell}>{cell}</th>)}</tr></thead><tbody>{block.rows.map((row, index) => <tr key={index}>{row.map((cell, column) => <td key={column}>{cell}</td>)}</tr>)}</tbody></table></div>;
    case 'figure': return <figure className="lesson-figure"><a href={block.src} target="_blank" rel="noreferrer" aria-label={`${block.alt}. Открыть крупнее в новой вкладке`}>
      {/* Locally generated vector diagrams stay sharp at any zoom level. */}
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={block.src} alt={block.alt} width={800} height={400} loading="lazy" />
    </a><figcaption>{block.alt}<span>{block.credit} · открыть крупнее ↗</span></figcaption></figure>;
  }
}

export function LessonArticle({ lesson, questions, onQuestion, currentId, onCatalog }: {
  lesson: Lesson; questions: TheoryQuestion[]; onQuestion: (id: number) => void;
  currentId?: number; onCatalog?: () => void;
}) {
  const related = lesson.questionIds.map((id) => questions.find((question) => question.id === id)).filter((q): q is TheoryQuestion => !!q);
  return <article className="lesson-article">
    <header className="lesson-header">
      <p className="lesson-kicker">{lesson.chapter} · {lesson.minutes} мин чтения</p>
      <h2>{lesson.title}</h2>
      <p className="lesson-count">{lesson.questionIds.length} вопросов по теме</p>
    </header>
    <div className="lesson-body">{lesson.blocks.map((block, index) => <Block key={index} block={block} />)}</div>
    <section className="lesson-practice" aria-label="Вопросы по теме">
      <h3>Закрепить на вопросах</h3>
      <p>Выберите вопрос, чтобы перейти к тренировке.</p>
      <div className="lesson-question-links">{related.map((question) => <button key={question.id} onClick={() => onQuestion(question.id)} aria-current={question.id === currentId ? 'true' : undefined} title={question.question}>№{question.id}</button>)}</div>
      <details className="lesson-question-details"><summary>Посмотреть формулировки</summary><ul>{related.map((question) => <li key={question.id}><button onClick={() => onQuestion(question.id)}>№{question.id} · {question.question}</button></li>)}</ul></details>
    </section>
    <footer className="lesson-sources">
      <h3>Источники и дальнейшее чтение</h3>
      <ul>{lesson.sourceIds.map((id) => { const source = COURSE.sources[id]; return <li key={id}><a href={source.url} target="_blank" rel="noreferrer">{source.title} ↗</a><p>{source.detail}</p></li>; })}</ul>
      <p className="lesson-credit">Авторский учебный текст. Источники проверены 21 сентября 2026. Нормативные ответы относятся к исходному перечню; условия реальной работы проверяйте по действующим документам.</p>
      {onCatalog && <button className="lesson-catalog-link" onClick={onCatalog}>Все {LESSONS.length} тем →</button>}
    </footer>
  </article>;
}

export function TheoryLibrary({ questions, initialId, onQuestion }: {
  questions: TheoryQuestion[]; initialId: string | null; onQuestion: (id: number) => void;
}) {
  const [query, setQuery] = useState('');
  const [chapter, setChapter] = useState('');
  const [category, setCategory] = useState<number | null>(null);
  const [activeId, setActiveId] = useState(initialId ?? LESSONS[0].id);
  const [mobileReading, setMobileReading] = useState(initialId !== null);
  const articleRef = useRef<HTMLDivElement>(null);
  const results = useMemo(() => filterLessons(query, chapter, category, questions), [query, chapter, category, questions]);
  const active = results.find((lesson) => lesson.id === activeId) ?? results[0];

  function selectLesson(id: string) {
    setActiveId(id);
    setMobileReading(true);
    requestAnimationFrame(() => {
      articleRef.current?.focus({ preventScroll: true });
      articleRef.current?.scrollIntoView({ block: 'start', behavior: 'instant' });
    });
  }

  return <section className={`theory-library ${mobileReading && active ? 'is-reading' : ''}`}>
    <div className="library-heading"><div><p className="eyebrow">Учебник радиолюбителя</p><h1>Теория по темам</h1><p>{LESSONS.length} небольших уроков · все 426 вопросов · схемы и примеры</p></div><span className="library-edition">По перечню СРР 2023</span></div>
    <div className="library-grid">
      <aside className="library-sidebar">
        <label className="library-search">Найти тему или вопрос<input type="search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="КСВ, конденсатор или №148" /></label>
        <div className="library-filters"><label>Раздел<select value={chapter} onChange={(event) => setChapter(event.target.value)}><option value="">Все разделы</option>{COURSE.chapters.map((name) => <option key={name}>{name}</option>)}</select></label><label>Категория<select value={category ?? ''} onChange={(event) => setCategory(event.target.value ? Number(event.target.value) : null)}><option value="">Все категории</option>{[4, 3, 2, 1].map((number) => <option key={number} value={number}>{number}-я категория</option>)}</select></label></div>
        <p className="library-results" role="status">Найдено тем: {results.length} из {LESSONS.length}</p>
        <nav className="library-toc" aria-label="Темы учебника">{results.map((lesson) => <button key={lesson.id} onClick={() => selectLesson(lesson.id)} className={lesson.id === active?.id ? 'active' : ''} aria-current={lesson.id === active?.id ? 'page' : undefined}><span>{lesson.chapter}</span><b>{lesson.title}</b><small>{lesson.questionIds.length} вопросов · {lesson.minutes} мин</small></button>)}</nav>
        {!results.length && <div className="library-empty"><p>По этому запросу тем нет.</p><button onClick={() => { setQuery(''); setChapter(''); setCategory(null); }}>Сбросить поиск и фильтры</button></div>}
      </aside>
      <div className="library-reading" ref={articleRef} tabIndex={-1}>
        {active ? <><button className="library-back" onClick={() => setMobileReading(false)}>← К списку тем</button><LessonArticle key={active.id} lesson={LESSON_BY_ID[active.id]} questions={questions} onQuestion={onQuestion} /><div className="library-pagination">{results.indexOf(active) > 0 && <button onClick={() => selectLesson(results[results.indexOf(active) - 1].id)}>← Предыдущая тема</button>}{results.indexOf(active) < results.length - 1 && <button onClick={() => selectLesson(results[results.indexOf(active) + 1].id)}>Следующая тема →</button>}</div></> : <div className="library-empty"><h2>Попробуйте другой запрос</h2><p>Можно искать по названию, тексту урока или номеру вопроса от 1 до 426.</p></div>}
      </div>
    </div>
  </section>;
}
