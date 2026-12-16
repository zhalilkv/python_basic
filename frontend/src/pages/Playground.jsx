import { useState } from 'react'
import { api } from '../api'
import { useReward } from '../context/RewardContext'
import CodeEditor from '../components/CodeEditor'
import Output from '../components/Output'

const SNIPPETS = {
  'Привет': 'name = input("Как тебя зовут? ")\nprint(f"Привет, {name}! Добро пожаловать в Python 🐍")',
  'Угадай число': 'import random\n\nsecret = random.randint(1, 10)\nguess = int(input())\nif guess == secret:\n    print("Угадал! 🎉")\nelse:\n    print("Не угадал, это было", secret)',
  'Ёлочка': 'for i in range(1, 6):\n    print(" " * (5 - i) + "*" * (2 * i - 1))\nprint("    |")',
  'Таблица умножения': 'for i in range(1, 6):\n    print("\\t".join(str(i * j) for j in range(1, 6)))',
}

export default function Playground() {
  const [code, setCode] = useState(SNIPPETS['Привет'])
  const [stdin, setStdin] = useState('Аня')
  const [result, setResult] = useState(null)
  const [running, setRunning] = useState(false)
  const { celebrate } = useReward()

  const run = async () => {
    setRunning(true)
    try {
      const r = await api.post('/run', { code, stdin })
      setResult(r)
      celebrate({ new_badges: r.new_badges })
    } catch (e) {
      setResult({ ok: false, stdout: '', stderr: e.message })
    } finally {
      setRunning(false)
    }
  }

  return (
    <div className="playground">
      <div className="page-title">
        <h1>🧪 Песочница</h1>
        <p className="muted">Пиши любой код на Python и запускай его прямо здесь.</p>
      </div>
      <div className="snippets">
        {Object.keys(SNIPPETS).map((k) => (
          <button key={k} className="chip" onClick={() => { setCode(SNIPPETS[k]); setResult(null) }}>{k}</button>
        ))}
      </div>
      <div className="playground-grid">
        <div className="card">
          <CodeEditor value={code} onChange={setCode} onRun={run} height="380px" />
          <div className="runnable-bar">
            <button className="btn btn-run" onClick={run} disabled={running}>▶ Запустить (Ctrl+Enter)</button>
          </div>
        </div>
        <div className="side">
          <div className="card">
            <h3>⌨️ Ввод (stdin)</h3>
            <textarea value={stdin} onChange={(e) => setStdin(e.target.value)} rows={4}
                      placeholder="Данные для input(), по одной строке" />
          </div>
          <div className="card">
            <h3>🖥️ Вывод</h3>
            <Output result={result} running={running} />
          </div>
        </div>
      </div>
    </div>
  )
}
