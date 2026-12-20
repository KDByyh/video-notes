// ==UserScript==
// @name         B站视频 → DSH 笔记
// @namespace    dsh.video-notes
// @version      1.3
// @description  在 B 站视频页右下角加一个按钮，把当前链接投给本机 DSH 全局队列
// @match        https://www.bilibili.com/video/*
// @grant        GM_xmlhttpRequest
// @connect      127.0.0.1
// @run-at       document-idle
// ==/UserScript==

// 队列位置与工作区无关：%USERPROFILE%\.dsh\video-notes-hook\queue.jsonl
// TOKEN 来自同一数据目录的 token.txt（32 位，改了要同步这里）
(function () {
  'use strict';
  const ENDPOINT = 'http://127.0.0.1:8765/hook';
  const TOKEN = '__TOKEN__';

  if (!/^[0-9a-f]{32}$/i.test(TOKEN)) return;

  const btn = document.createElement('button');
  btn.textContent = '📝 提取笔记';
  btn.style.cssText = [
    'position:fixed', 'right:24px', 'bottom:120px', 'z-index:999999',
    'padding:10px 16px', 'border:0', 'border-radius:999px',
    'background:linear-gradient(135deg,#00aeec,#0087c1)',
    'color:#fff', 'font-size:14px', 'font-weight:600',
    'box-shadow:0 4px 16px rgba(0,174,236,.45)', 'cursor:pointer'
  ].join(';');

  const toast = (msg, bad) => {
    const tip = document.createElement('div');
    tip.textContent = msg;
    tip.style.cssText = [
      'position:fixed', 'right:24px', 'bottom:176px', 'z-index:999999',
      'padding:8px 14px', 'border-radius:8px', 'font-size:13px', 'color:#fff',
      'background:' + (bad ? '#e5484d' : '#1f9d55')
    ].join(';');
    document.body.appendChild(tip);
    setTimeout(() => tip.remove(), 2600);
  };

  btn.onclick = () => {
    const url = new URL(location.origin + location.pathname);
    const parts = new URLSearchParams(location.search).getAll('p');
    if (parts.length > 1 || (parts.length && !/^[1-9][0-9]*$/.test(parts[0]))) {
      toast('请确认分集编号', true);
      return;
    }
    if (parts.length) url.searchParams.set('p', parts[0]);
    btn.disabled = true;
    btn.textContent = '提交中…';
    GM_xmlhttpRequest({
      method: 'POST',
      url: ENDPOINT,
      headers: { 'Content-Type': 'application/json', 'X-Token': TOKEN },
      data: JSON.stringify({ url: url.href, title: document.title }),
      timeout: 5000,
      onload: (r) => {
        let ok = r.status === 200;
        try { ok = ok && JSON.parse(r.responseText).ok !== false; } catch (e) {}
        if (ok) {
          toast('已加入队列，回到 DSH 说「处理队列」');
          btn.textContent = '✅ 已入队';
          setTimeout(() => { btn.textContent = '📝 提取笔记'; btn.disabled = false; }, 3000);
        } else {
          toast('失败 HTTP ' + r.status, true);
          btn.textContent = '📝 提取笔记'; btn.disabled = false;
        }
      },
      onerror: () => {
        toast('连不上本地服务，先启动 hook_server.py', true);
        btn.textContent = '📝 提取笔记'; btn.disabled = false;
      },
      ontimeout: () => {
        toast('超时：服务没在运行？', true);
        btn.textContent = '📝 提取笔记'; btn.disabled = false;
      }
    });
  };

  document.body.appendChild(btn);
})();
