import { useState } from 'react'
import { api } from '../api'
import { useReward } from '../context/RewardContext'
import CodeEditor from './CodeEditor'
import Output from './Output'

// An editable example inside a lesson that the learner can run.
export default function RunnableCode({ initial }) {
  const [code, setCode] = useState(initial)
  const [result, setResult] = useState(null)
  const [running, setRunning] = useState(false)
  const { celebrate } = useReward()

  const run = async () => {
    setRunning(true)
    try {
      const r = await api.post('/run', { code })
      setResult(r)
      celebrate({ new_badges: r.new_badges })
    } catch (e) {
      setResult({ ok: false, stdout: '', stderr: e.message })
    } finally {
      setRunning(false)
    }
  }

  const lines = initial.split('\n').length
  return (
    <div className="runnable">
      <CodeEditor value={code} onChange={setCode} onRun={run} height={`${Math.max(lines, 2) * 22 + 16}px`} />
      <div className="runnable-bar">
        <button className="btn btn-run btn-sm" onClick={run} disabled={running}>▶ Запустить</button>
        {code !== initial && <button className="btn btn-ghost btn-sm" onClick={() => { setCode(initial); setResult(null) }}>↺ Сбросить</button>}
      </div>
      {(result || running) && <Output result={result} running={running} />}
    </div>
  )
}
