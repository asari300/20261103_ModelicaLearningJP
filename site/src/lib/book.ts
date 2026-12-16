// 章・演習の見出し（本文の最初の H1）。Markdown に frontmatter が無いので本文から読む
export const h1 = (entry: { id: string; body?: string }) => entry.body?.match(/^# (.+)$/m)?.[1] ?? entry.id;
