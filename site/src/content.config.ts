// 正本は ../book の Markdown。ここでは読むだけで、site/ に章の文章を写さない。
import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';

const book = (base: string, pattern: string) => defineCollection({ loader: glob({ base, pattern }) });

export const collections = {
  chapters: book('../book/chapters', '*.md'),
  exercises: book('../book/exercises', '*.md'),
  // 目次（index.md）、用語集、参考文献
  front: book('../book', '{index,glossary,references}.md'),
};
