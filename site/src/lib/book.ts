// 章・演習の見出し（本文の最初の H1）。Markdown に frontmatter が無いので本文から読む
// 掘り下げ資料のページの URL の部分: README は /deep-dive/、<話題>/index は /deep-dive/<話題>/、他は /deep-dive/<話題>/<名前>/
export const deepSlug = (id: string) => (id === 'readme' ? undefined : id.replace(/\/index$/, ''));
export const h1 = (entry: { id: string; body?: string }) => entry.body?.match(/^# (.+)$/m)?.[1] ?? entry.id;
