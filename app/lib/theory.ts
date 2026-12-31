import courseData from '../data/theory.json';

export type TheoryBlock =
  | { kind: 'heading' | 'paragraph' | 'note' | 'formula'; text: string }
  | { kind: 'list'; items: string[] }
  | { kind: 'table'; headers: string[]; rows: string[][] }
  | { kind: 'figure'; src: string; alt: string; credit: string };

export type Lesson = {
  id: string;
  title: string;
  chapter: string;
  questionIds: number[];
  sourceIds: string[];
  summary: string;
  selfCheck: string;
  minutes: number;
  blocks: TheoryBlock[];
};
type Source = { title: string; url: string; detail: string };
export const COURSE = courseData as unknown as {
  version: number; reviewedAt: string; authorship: string;
  chapters: string[]; lessons: Lesson[]; sources: Record<string, Source>;
};
export const LESSONS = COURSE.lessons;
export const LESSON_BY_ID = Object.fromEntries(LESSONS.map((lesson) => [lesson.id, lesson]));

export type TheoryQuestion = {
  id: number; question: string; categories: number[]; theoryTopicId: string;
};

export function filterLessons(query: string, chapter: string, category: number | null, questions: TheoryQuestion[]) {
  const words = query.trim().toLocaleLowerCase('ru').replace(/^№\s*/, '').split(/\s+/).filter(Boolean);
  const questionById = new Map(questions.map((question) => [question.id, question]));
  return LESSONS.filter((lesson) => {
    if (chapter && chapter !== lesson.chapter) return false;
    const related = lesson.questionIds.map((id) => questionById.get(id)).filter((q): q is TheoryQuestion => !!q && (category === null || q.categories.includes(category)));
    if (!related.length) return false;
    if (words.length === 1 && /^\d+$/.test(words[0])) return related.some((question) => question.id === Number(words[0]));
    const content = `${lesson.title} ${lesson.chapter} ${JSON.stringify(lesson.blocks)} ${related.map((q) => q.question).join(' ')}`.toLocaleLowerCase('ru');
    return words.every((word) => content.includes(word));
  });
}
