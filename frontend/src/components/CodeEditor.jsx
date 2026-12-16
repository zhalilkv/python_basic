import CodeMirror from '@uiw/react-codemirror'
import { python } from '@codemirror/lang-python'
import { tokyoNight } from '@uiw/codemirror-theme-tokyo-night'

export default function CodeEditor({ value, onChange, height = '220px', onRun }) {
  return (
    <div className="editor"
         onKeyDown={(e) => { if (onRun && (e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); onRun() } }}>
      <CodeMirror
        value={value}
        height={height}
        theme={tokyoNight}
        extensions={[python()]}
        onChange={onChange}
        basicSetup={{ lineNumbers: true, foldGutter: false, highlightActiveLine: true }}
      />
    </div>
  )
}
