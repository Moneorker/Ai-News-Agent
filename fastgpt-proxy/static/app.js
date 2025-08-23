function injectChart(html) {
    const wrap = document.getElementById('chart');
    wrap.innerHTML = '';
  
    // 在外部 JS 文件里，不会有 “</script> 提前闭合外层” 的问题，
    // 但如果你更放心，也可以保留这句逃逸：
    // html = String(html).replace(/<\/script/gi, '<\\/script');
  
    const iframe = document.createElement('iframe');
    iframe.style.width = '100%';
    iframe.style.height = '440px';
    iframe.style.border = '0';
  
    // 在 iframe 内部加载 echarts，再把后端返回的 chart_html 塞进去
    iframe.srcdoc =
      '<!doctype html><html><head><meta charset="utf-8">' +
      '<script src="https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"></script>' +
      '</head><body>' + html + '</body></html>';
  
    wrap.appendChild(iframe);
  }
  
  async function ask() {
    console.log('ask() clicked'); // 调试日志
    const q = document.getElementById('q').value.trim();
    document.getElementById('msg').textContent = '查询中…';
    document.getElementById('chart').innerHTML = '';
    document.getElementById('table').innerHTML = '';
  
    try {
      const r = await fetch('/query', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ question: q })
      });
      console.log('fetch /query status =', r.status);
      const d = await r.json();
  
      if (d.ok === false) {
        document.getElementById('msg').textContent = d.message || '出错了';
        return;
      }
  
      document.getElementById('msg').textContent = (d.type === 'sql' ? (d.sql || '') : '');
  
      // 图表
      if (d.chart_html) {
        injectChart(d.chart_html);
      } else {
        document.getElementById('chart').textContent = d.nodata ? '暂无数据' : '';
      }
  
      // 表格兜底
      if (Array.isArray(d.columns) && Array.isArray(d.rows) && d.rows.length) {
        const th = '<tr>' + d.columns.map(c => `<th>${c}</th>`).join('') + '</tr>';
        const trs = d.rows.map(r => '<tr>' + r.map(c => `<td>${c ?? ''}</td>`).join('') + '</tr>').join('');
        document.getElementById('table').innerHTML = `<table>${th}${trs}</table>`;
      }
  
      // 纯文本
      if (d.type === 'doc') {
        document.getElementById('chart').innerHTML = '';
        document.getElementById('table').innerHTML =
          `<div style="margin-top:12px;white-space:pre-wrap">${d.answer || ''}</div>`;
      }
    } catch (e) {
      console.error(e);
      document.getElementById('msg').textContent = '请求失败：' + e;
    }
  }
  
  // 页面加载完成后再绑定按钮，避免找不到元素
  document.addEventListener('DOMContentLoaded', () => {
    document.getElementById('go').addEventListener('click', ask);
  });
  