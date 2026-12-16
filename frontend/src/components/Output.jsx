export default function Output({ result, running }) {
  if (running) return <pre className="output output-muted">⏳ Выполняется…</pre>
  if (!result) return <pre className="output output-muted">Здесь появится результат. Нажмите «Запустить» или Ctrl+Enter.</pre>
  return (
    <pre className={`output ${result.ok ? '' : 'output-error'}`}>
      {result.stdout}
      {result.stderr && <span className="stderr">{result.stderr}</span>}
      {!result.stdout && !result.stderr && <span className="output-muted">(программа ничего не вывела)</span>}
    </pre>
  )
}
