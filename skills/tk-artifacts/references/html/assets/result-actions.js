(() => {
  window.bindTigerKitResultActions = (controls, readResult) => {
    const filename = controls.dataset.tkResultActions;
    const copy = controls.querySelector('[data-result-copy]');
    const download = controls.querySelector('[data-result-download]');
    const status = controls.querySelector('[data-result-status]');
    const serialize = () => JSON.stringify(readResult(), null, 2) + '\n';
    let manual;
    controls.hidden = false;
    copy.addEventListener('click', async () => {
      const text = serialize();
      try {
        await navigator.clipboard.writeText(text);
        if (manual) manual.hidden = true;
        status.textContent = '결과를 복사했습니다.';
      } catch {
        if (!manual) {
          manual = document.createElement('textarea');
          manual.readOnly = true;
          manual.rows = 5;
          manual.setAttribute('aria-label', '복사할 결과 JSON');
          controls.append(manual);
        }
        manual.hidden = false;
        manual.value = text;
        manual.focus();
        manual.select();
        status.textContent = '자동 복사가 차단됐습니다. 선택된 결과를 직접 복사해 주세요.';
      }
    });
    download.addEventListener('click', () => {
      const url = URL.createObjectURL(new Blob([serialize()], {type: 'application/json'}));
      const link = document.createElement('a');
      link.href = url;
      link.download = filename;
      document.body.append(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      status.textContent = '다운로드를 요청했습니다. 브라우저의 다운로드 목록을 확인해 주세요.';
    });
  };

  document.querySelectorAll('[data-tk-result-actions]').forEach(controls => {
    const data = controls.querySelector(':scope > script[type="application/json"]');
    if (data) window.bindTigerKitResultActions(controls, () => JSON.parse(data.textContent));
  });
})();
