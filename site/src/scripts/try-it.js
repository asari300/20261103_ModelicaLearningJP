// S126: <modelica-try-it>。押すまで外部へ接続しない。押すと、同じ要素の中のリンク（版を固定した外部の URL）を iframe で開く。
// sandbox は allow-scripts allow-same-origin だけ（Playground は自分のオリジンで WASM と Worker を動かす。親とはオリジンが違うので、
// フレームの中から親は触れず、popup・form・top の遷移・download は許さない）。allow（権限ポリシー）は付けない: 親が cross-origin isolated でないので効かない。
class ModelicaTryIt extends HTMLElement {
  connectedCallback() {
    const link = this.querySelector('a[data-try-it-open]');
    if (!link || this.querySelector('button')) return;
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = '外部のサイトを読み込んで、ここで動かす';
    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    const slot = document.createElement('div');
    this.querySelector('.try-it-note').after(button, status, slot);
    button.addEventListener('click', () => {
      button.disabled = true;
      status.textContent = '読み込み中です。初回は十数秒かかります。動かないときは下のリンクを使ってください。';
      const frame = document.createElement('iframe');
      frame.title = `OpenModelica Playground（${this.dataset.model} のシミュレーション）`;
      frame.loading = 'lazy';
      frame.referrerPolicy = 'no-referrer';
      frame.setAttribute('sandbox', 'allow-scripts allow-same-origin');
      frame.addEventListener('load', () => {
        status.textContent = '読み込みました。開いた直後に自動で実行されます。実行されないときは、画面の Run を押します。';
        frame.focus();
      });
      frame.src = link.href;
      slot.replaceChildren(frame);
    }, { once: true });
  }
}
customElements.define('modelica-try-it', ModelicaTryIt);
