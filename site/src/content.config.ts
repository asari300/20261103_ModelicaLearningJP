// 正本は ../book の Markdown。ここでは読むだけで、site/ に章の文章を写さない。
import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';

const book = (base: string, pattern: string) => defineCollection({ loader: glob({ base, pattern }) });

export const collections = {
  chapters: book('../book/chapters', '*.md'),
  exercises: book('../book/exercises', '*.md'),
  // 掘り下げ資料（章の外。S123）。_ で始まるファイル（雛形）は出さない
  deepdive: book('../book/deep-dive', ['**/*.md', '!**/_*.md']),
  // 付録（Notebook で学ぶ。S162）。章の外で、36 章の番号・字数の上限・型の検査に入らない
  appendix: book('../book/appendix', ['**/*.md']),
  // 章の外の入口（インストール無しで動かす。S126）
  start: book('../book/start', '*.md'),
  // 目次（index.md）、用語集、参考文献
  front: book('../book', '{index,glossary,references}.md'),
};
