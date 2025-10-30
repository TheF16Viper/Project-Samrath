import React, { useState } from 'react';

export default function ProjectSamarthQA() {
  const [q, setQ] = useState('');
  const [loading, setLoading] = useState(false);
  const [resp, setResp] = useState(null);
  const [error, setError] = useState(null);

  function handleAsk(e) {  
    e.preventDefault();
    setError(null);
    setResp(null);
    if (!q.trim()) return setError('Please type a question.');
    setLoading(true);
    fetch("http://127.0.0.1:5000/api/query", {
       method: "POST",
       headers: { "Content-Type": "application/json" },
       body: JSON.stringify({ question: q }),
})

      .then((r) => {
        if (!r.ok) return r.text().then((text) => { throw new Error(text); });
        return r.json();
      })
      .then((data) => setResp(data))
      .catch((err) => setError(err.message || String(err)))
      .finally(() => setLoading(false));
  }

  return (

    React.createElement('div', { className: 'min-h-screen bg-slate-50 p-6 flex items-start justify-center' },
      React.createElement('div', { className: 'w-full max-w-3xl bg-white shadow-lg rounded-2xl p-6' },
        React.createElement('h2', { className: 'text-2xl font-semibold mb-2' }, 'Ask Me Anything?'),
        React.createElement('p', { className: 'text-sm text-slate-500 mb-4' }, 'Ask natural-language questions about agriculture & climate (data sourced from data.gov.in / IMD / Ministry datasets). Answers include traceable citations.'),

        React.createElement('form', { onSubmit: handleAsk, className: 'mb-4' },
          React.createElement('textarea', {
            value: q,
            onChange: (e) => setQ(e.target.value),
            placeholder: 'e.g. "Compare average annual rainfall in Maharashtra and Karnataka for the last 5 available years and list the top 3 produced crops by volume in each state."',
            className: 'w-full border rounded-lg p-3 h-28 resize-none'
          }),
          React.createElement('div', { className: 'flex items-center gap-2 mt-3' },
            React.createElement('button', { type: 'submit', className: 'px-4 py-2 bg-indigo-600 text-white rounded-lg shadow-sm', disabled: loading }, loading ? 'Thinking…' : 'Ask'),
            React.createElement('button', { type: 'button', className: 'px-3 py-2 border rounded-lg', onClick: () => { setQ(''); setResp(null); setError(null); } }, 'Clear'),
            React.createElement('span', { className: 'text-sm text-slate-400 ml-auto' }, 'Backend: http://127.0.0.1:5000/api/query')
          )
        ),

        error && React.createElement('div', { className: 'text-red-600 mb-3' }, 'Error: ', error),

        resp && React.createElement('div', { className: 'border-t pt-4' },
          React.createElement('h2', { className: 'font-medium text-lg' }, 'Answer'),
          React.createElement('div', { className: 'prose mb-3', dangerouslySetInnerHTML: { __html: resp.answer_html || resp.answer } }),

          React.createElement('h3', { className: 'font-medium' }, 'Citations'),
          React.createElement('ul', { className: 'list-disc pl-6' },
            resp.citations?.map((c, i) => React.createElement('li', { key: i }, React.createElement('a', { className: 'underline', href: c.url, target: '_blank', rel: 'noreferrer' }, c.label || c.url)))
          ),

          resp.trace && React.createElement('details', { className: 'mt-3' },
            React.createElement('summary', { className: 'cursor-pointer' }, 'Data trace & query log'),
            React.createElement('pre', { className: 'text-xs p-2 bg-slate-50 rounded mt-2 overflow-auto' }, JSON.stringify(resp.trace, null, 2))
          )
        ),

      )
    )
  );
}



